// wwof - fit Wesley's animations to the female characters played with --player_character (Arana, Cathy, Caroline).
//
// The player always plays Wesley's animation set ("wesley", data\anims\player). Its animations store every bone's
// position as well as its rotation (20 Dec, decoded from the .blb files: position track type 0x1DC686E0, keys of
// three big-endian u16, value = q / 65535 * 2000 - 1000 cm). Those positions are Wesley's bone lengths: spine 17.4 cm,
// neck 19.1, head 8.3, where the female skeleton (the same in janice, khaty, caroline and spiderGirl .diesel, and
// the same bind pose in all four meshes) has 12.9, 25.9 and 3.1. So her bones are moved to his lengths: the head
// rises about 6 cm and a slim model shows it as a stretched neck (Arana, user screenshot 20 Dec 12:30). Janice, the
// game's own female skin, is the same skeleton; her heavy build hides it.
//
// The animations are zlib-compressed (stream + LE u32 size) and loaded from each level's LinearFile, whose 64 KB
// blocks are compressed again, so the read filter can't reach them. They are decompressed by the game's one-shot
// Decompress(dest, dest_size, src, src_size) at 0x8254C010 (inflateInit_ "1.2.3", inflate(Z_FINISH), inflateEnd;
// found from zlib's version string in the decrypted xex). It's hooked here: after it returns, a player animation
// (known by its compressed bytes, below) has every position key of a bone in the table rewritten in place:
//   new = female rest + (key - Wesley's rest) * (female length / Wesley's length)
// so a still bone gets her length and an animated one (roll bones, IK slides) keeps its motion, scaled. The hips,
// stored in another frame than the model's, are scaled by the height ratio (93.85 / 97). Rotations, Wesley's jacket
// and helper bones (not in her skeleton) and everything else are untouched; the data keeps its size.
//
// Enemies use the same rig (their animations have the jacket bones too), so the content can't tell a player
// animation from an enemy's. At start-up the first 256 compressed bytes of every compiled\x360\data\anims\player\*.blb
// in quick.bundle are hashed (the level packs hold byte-identical copies, checked 20 Dec); only a decompress whose
// source starts with one of them is changed. Nothing happens for any other character.

#include "generated/default/wwof_pch.h"

#include "anim_retarget.h"

#include <atomic>
#include <cctype>
#include <filesystem>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <mutex>
#include <string>
#include <string_view>
#include <thread>
#include <unordered_map>
#include <unordered_set>
#include <vector>

#include <rex/cvar.h>
#include <rex/hook.h>
#include <rex/logging.h>
#include <rex/runtime.h>

REXCVAR_DEFINE_BOOL(anim_retarget, true, "Gameplay",
                    "Fit Wesley's animations to the female skeleton when playing as Arana, Cathy or Caroline");
REXCVAR_DEFINE_BOOL(anim_retarget_log, false, "Debug",
                    "Log every animation the game decompresses with anim_retarget on: fitted (by name) or not");

REX_EXTERN(__imp__sub_8254C010);

namespace wwof::anim_retarget {

namespace {

struct Bone {
  float wesley[3];  // wesley.diesel's rest position (local)
  float female[3];  // the female skeleton's (spiderGirl.diesel; janice, khaty and caroline are the same)
};

// Every bone of spiderGirl.diesel (a superset of the others: her face rig) also in wesley.diesel, root_point left out
// (generated 20 Dec from the models in quick.bundle, db\model\wesley.diesel and db\model\s\spiderGirl.diesel).
const std::unordered_map<std::string_view, Bone> kBones = {
    {"Hips", {{0.0000f, 97.0000f, 0.0000f}, {0.0000f, 93.8521f, 0.6123f}}},
    {"wesley_sound_xtr", {{0.0000f, 0.0000f, 0.0000f}, {0.0000f, 0.0000f, 0.0000f}}},
    {"LeftUpLeg", {{-5.9704f, -9.2403f, 1.8855f}, {-6.4797f, -9.3057f, -0.2553f}}},
    {"LeftUpLegRoll", {{21.4666f, 0.0000f, -0.0000f}, {21.7547f, 0.0000f, 0.0000f}}},
    {"LeftLeg", {{21.4666f, -0.0000f, 0.0000f}, {21.7547f, -0.0000f, 0.0000f}}},
    {"LeftLegRoll", {{20.2928f, 0.0000f, 0.0003f}, {18.6276f, 0.0000f, -0.0000f}}},
    {"LeftFoot", {{20.2928f, -0.0000f, 0.0003f}, {18.6276f, 0.0000f, 0.0000f}}},
    {"LeftToeBase", {{11.7947f, 0.0000f, -4.3992f}, {10.5380f, 0.4539f, -4.8518f}}},
    {"Spine", {{1.5535f, 0.0001f, 0.0856f}, {5.1349f, 0.2603f, 0.1085f}}},
    {"Spine1", {{17.4154f, 0.0000f, 0.0000f}, {12.7908f, -0.2603f, 1.9457f}}},
    {"Spine2", {{16.0620f, -0.0000f, 0.0000f}, {13.2171f, 0.0000f, 1.1257f}}},
    {"LeftShoulder", {{9.7922f, -3.8364f, -0.3271f}, {12.7917f, -3.1107f, -2.7350f}}},
    {"LeftArm", {{16.1967f, 0.0000f, 0.0000f}, {13.5575f, -0.0000f, -0.0000f}}},
    {"LeftArmRoll", {{13.6705f, 0.0000f, -0.0000f}, {13.6663f, 0.0000f, -0.0000f}}},
    {"LeftForeArm", {{13.6705f, 0.0004f, 0.0000f}, {13.6663f, 0.0000f, -0.0000f}}},
    {"LeftForeArmRoll", {{12.0630f, -0.0000f, 0.0000f}, {11.9483f, 0.0000f, 0.0000f}}},
    {"LeftHand", {{12.0630f, 0.0000f, 0.0000f}, {11.9483f, 0.0000f, 0.0000f}}},
    {"wesley_LeftWeapon_xtr", {{11.1702f, -1.8082f, 4.4773f}, {11.1266f, -1.9898f, 4.6536f}}},
    {"LeftHandIndex", {{4.0514f, -0.3698f, 1.2625f}, {2.9665f, -0.1976f, 1.2577f}}},
    {"LeftHandIndex1", {{7.9443f, 0.0000f, 0.0000f}, {6.3994f, 0.1970f, -0.6713f}}},
    {"LeftHandIndex2", {{3.2059f, -0.0000f, 0.0000f}, {3.3024f, -0.4840f, -0.0954f}}},
    {"LeftHandIndex3", {{3.1305f, 0.0000f, 0.0000f}, {2.5894f, -0.0086f, 0.0067f}}},
    {"LeftHandIndex4", {{2.6321f, -0.0153f, -0.0687f}, {1.9736f, -0.0583f, -0.1252f}}},
    {"LeftHandMiddle", {{4.0536f, 0.1157f, 0.0076f}, {2.9685f, 0.2588f, 0.0780f}}},
    {"LeftHandMiddle1", {{7.4539f, 0.0000f, -0.0000f}, {6.5408f, 0.1021f, -0.5041f}}},
    {"LeftHandMiddle2", {{3.6474f, 0.0000f, 0.0000f}, {3.2902f, -0.1953f, -0.1252f}}},
    {"LeftHandMiddle3", {{3.1857f, -0.0000f, 0.0000f}, {2.7648f, -0.2853f, -0.0082f}}},
    {"LeftHandMiddle4", {{2.7665f, 0.0017f, -0.0983f}, {2.1716f, -0.0511f, -0.0683f}}},
    {"LeftHandPinky", {{3.6740f, 0.0954f, -2.1552f}, {2.6118f, 0.2397f, -1.9550f}}},
    {"LeftHandPinky1", {{6.4768f, 0.0000f, -0.0000f}, {5.8037f, 0.2191f, -0.4108f}}},
    {"LeftHandPinky2", {{2.6844f, 0.0000f, -0.0000f}, {2.6372f, -0.3364f, -0.0857f}}},
    {"LeftHandPinky3", {{2.4976f, 0.0543f, -0.0057f}, {2.0993f, 0.0855f, -0.0006f}}},
    {"LeftHandPinky4", {{2.1535f, -0.2300f, 0.0154f}, {1.4883f, -0.2918f, 0.0145f}}},
    {"LeftHandThumb", {{2.0334f, -0.8713f, 0.5988f}, {0.3342f, -0.1053f, 0.6680f}}},
    {"LeftHandThumb1", {{3.1759f, 0.0000f, 0.0000f}, {2.3466f, -0.7312f, -0.5581f}}},
    {"LeftHandThumb2", {{4.1113f, 0.0000f, 0.0000f}, {3.6452f, -0.1153f, -0.1019f}}},
    {"LeftHandThumb3", {{3.1568f, 0.0000f, 0.0000f}, {3.1094f, 0.0467f, -0.0168f}}},
    {"LeftHandThumb4", {{3.0590f, -0.0016f, 0.0006f}, {2.5761f, 0.0062f, 0.0839f}}},
    {"LeftHandRing", {{3.8543f, 0.1196f, -0.9972f}, {2.7812f, 0.2624f, -0.8664f}}},
    {"LeftHandRing1", {{7.2603f, 0.0000f, 0.0000f}, {6.4193f, 0.1088f, -0.5978f}}},
    {"LeftHandRing2", {{3.0842f, 0.0000f, 0.0000f}, {2.9767f, 0.1458f, 0.0096f}}},
    {"LeftHandRing3", {{2.5540f, 0.0000f, -0.0000f}, {2.4507f, -0.3607f, -0.0342f}}},
    {"LeftHandRing4", {{2.6452f, 0.0001f, -0.0017f}, {1.9138f, -0.1717f, 0.0384f}}},
    {"Neck", {{19.1190f, -0.0000f, -0.9130f}, {25.4808f, -0.0000f, -4.5722f}}},
    {"Head", {{8.0249f, 0.0000f, 2.2630f}, {2.9955f, 0.0000f, 0.7896f}}},
    {"wesley_horn_xtr", {{20.7991f, 0.3738f, 14.1076f}, {15.1111f, -1.1689f, 17.7499f}}},
    {"null24", {{2.8446f, -0.1020f, 2.8839f}, {2.0704f, 0.0372f, 2.2296f}}},
    {"JawComisureReset", {{0.0000f, 0.0000f, 0.0000f}, {0.0000f, 0.0000f, 0.0000f}}},
    {"Jaw", {{0.0000f, 0.0000f, 0.0000f}, {0.0000f, 0.0000f, 0.0000f}}},
    {"null14", {{-1.5013f, -0.3918f, 8.0741f}, {-1.2801f, 0.0000f, 8.0971f}}},
    {"Lip3", {{0.0000f, 0.0000f, 0.0000f}, {0.0000f, 0.0000f, 0.0000f}}},
    {"null15", {{-1.4414f, -1.7997f, 7.5931f}, {-1.2291f, -1.3085f, 7.7110f}}},
    {"Lip4", {{0.0000f, 0.0000f, 0.0000f}, {0.0000f, 0.0000f, 0.0000f}}},
    {"null13", {{-1.4458f, 0.7627f, 7.7653f}, {-1.2291f, 1.3085f, 7.7110f}}},
    {"Lip2", {{0.0000f, 0.0000f, 0.0000f}, {0.0000f, 0.0000f, 0.0000f}}},
    {"JawComisure", {{0.0000f, 0.0000f, 0.0000f}, {0.0000f, 0.0000f, 0.0000f}}},
    {"null12", {{-1.0760f, -2.8513f, 6.8934f}, {-0.8034f, -2.3986f, 7.0797f}}},
    {"Lip1", {{0.0000f, 0.0000f, 0.0000f}, {0.0000f, 0.0000f, 0.0000f}}},
    {"null8", {{-1.0840f, 2.2051f, 7.2333f}, {-0.8034f, 2.3986f, 7.0797f}}},
    {"Lip5", {{0.0000f, 0.0000f, 0.0000f}, {0.0000f, 0.0000f, 0.0000f}}},
    {"null1", {{11.2875f, -1.3140f, 10.2752f}, {9.0048f, -1.2940f, 10.0188f}}},
    {"LeftEyeBrow1", {{0.0000f, 0.0000f, 0.0000f}, {0.0000f, 0.0000f, 0.0000f}}},
    {"null3", {{11.5932f, -3.5996f, 9.7808f}, {9.6088f, -3.1896f, 9.4632f}}},
    {"LeftEyeBrow2", {{0.0000f, 0.0000f, 0.0000f}, {0.0000f, 0.0000f, 0.0000f}}},
    {"null4", {{11.0274f, -5.3272f, 8.3187f}, {9.3130f, -4.9831f, 7.7670f}}},
    {"LeftEyeBrow3", {{0.0000f, 0.0000f, 0.0000f}, {0.0000f, 0.0000f, 0.0000f}}},
    {"null5", {{11.2341f, 1.6712f, 10.2752f}, {8.9525f, 1.6167f, 10.0188f}}},
    {"RightEyeBrow1", {{0.0000f, 0.0000f, 0.0000f}, {0.0000f, 0.0000f, 0.0000f}}},
    {"null6", {{11.4568f, 3.9771f, 9.7808f}, {9.4879f, 3.5328f, 9.4632f}}},
    {"RightEyeBrow2", {{0.0000f, 0.0000f, 0.0000f}, {0.0000f, 0.0000f, 0.0000f}}},
    {"null7", {{10.8295f, 5.6868f, 8.3188f}, {9.1278f, 5.3145f, 7.7671f}}},
    {"RightEyeBrow3", {{0.0000f, 0.0000f, 0.0000f}, {0.0000f, 0.0000f, 0.0000f}}},
    {"null9", {{2.3183f, 1.4998f, 10.8770f}, {1.7236f, 1.4891f, 10.2228f}}},
    {"Lip6", {{0.0000f, 0.0000f, 0.0000f}, {0.0000f, 0.0000f, 0.0000f}}},
    {"null10", {{2.3582f, 0.0422f, 11.1952f}, {1.7832f, 0.0319f, 10.5410f}}},
    {"Lip7", {{0.0000f, 0.0000f, 0.0000f}, {0.0000f, 0.0000f, 0.0000f}}},
    {"null11", {{2.3704f, -1.4156f, 10.8769f}, {1.7760f, -1.4263f, 10.2227f}}},
    {"Lip8", {{0.0000f, 0.0000f, 0.0000f}, {0.0000f, 0.0000f, 0.0000f}}},
    {"null16", {{5.0936f, -3.9770f, 9.5124f}, {4.6219f, -3.3995f, 9.1572f}}},
    {"LeftCheek", {{0.0000f, 0.0000f, 0.0000f}, {0.0000f, 0.0000f, 0.0000f}}},
    {"null17", {{4.9471f, 4.1574f, 9.5124f}, {4.4967f, 3.5633f, 9.1572f}}},
    {"RightCheek", {{0.0000f, 0.0000f, 0.0000f}, {0.0000f, 0.0000f, 0.0000f}}},
    {"null19", {{8.7452f, 3.4344f, 7.9132f}, {7.5439f, 3.0667f, 7.5647f}}},
    {"RightBlink", {{0.0003f, 0.0000f, -0.0000f}, {0.0003f, 0.0000f, -0.0000f}}},
    {"null18", {{8.8629f, -3.1179f, 7.9131f}, {7.6493f, -2.7937f, 7.5646f}}},
    {"LeftBlink", {{0.0000f, 0.0000f, 0.0000f}, {0.0000f, 0.0000f, 0.0000f}}},
    {"null20", {{9.2484f, -3.0861f, 8.1006f}, {7.6493f, -2.7937f, 7.5646f}}},
    {"LeftEyeLid", {{0.0000f, 0.0000f, 0.0000f}, {0.0000f, 0.0000f, 0.0000f}}},
    {"null21", {{9.1319f, 3.4164f, 8.1006f}, {7.5439f, 3.0667f, 7.5647f}}},
    {"RightEyeLid", {{0.0000f, 0.0000f, 0.0000f}, {0.0000f, 0.0000f, 0.0000f}}},
    {"null22", {{5.1210f, -1.2776f, 11.1907f}, {4.1402f, -0.8605f, 10.3860f}}},
    {"LeftNose", {{0.0000f, 0.0000f, 0.0000f}, {0.0000f, 0.0000f, 0.0000f}}},
    {"null23", {{5.0721f, 1.4607f, 11.1907f}, {4.1066f, 1.0086f, 10.3860f}}},
    {"RightNose", {{0.0000f, 0.0000f, 0.0000f}, {0.0000f, 0.0000f, 0.0000f}}},
    {"null27", {{9.2489f, -3.1113f, 8.1836f}, {7.6493f, -2.7937f, 7.5646f}}},
    {"LeftEye", {{0.0000f, 0.0000f, 0.0000f}, {0.0000f, 0.0000f, 0.0000f}}},
    {"null28", {{9.1311f, 3.4416f, 8.1836f}, {7.5439f, 3.0667f, 7.5647f}}},
    {"RightEye", {{0.0000f, 0.0004f, 0.0000f}, {0.0000f, 0.0004f, 0.0000f}}},
    {"RightShoulder", {{9.7919f, 3.8364f, -0.3271f}, {12.7919f, 3.1107f, -2.7351f}}},
    {"RightArm", {{-16.1967f, 0.0000f, 0.0000f}, {-13.5575f, 0.0003f, 0.0000f}}},
    {"RightArmRoll", {{-13.6705f, 0.0000f, 0.0000f}, {-13.6665f, 0.0002f, 0.0000f}}},
    {"RightForeArm", {{-13.6705f, 0.0000f, 0.0000f}, {-13.6660f, -0.0006f, -0.0000f}}},
    {"RightForeArmRoll", {{-12.0631f, -0.0000f, -0.0000f}, {-11.9483f, -0.0002f, -0.0000f}}},
    {"RightHand", {{-12.0630f, 0.0000f, 0.0000f}, {-11.9485f, 0.0007f, 0.0001f}}},
    {"wesley_RightWeapon_xtr", {{-11.1702f, 1.8082f, -4.4773f}, {-11.1265f, 1.9893f, -4.6538f}}},
    {"RightHandIndex", {{-4.0513f, 0.3701f, -1.2626f}, {-2.9663f, 0.1970f, -1.2578f}}},
    {"RightHandIndex1", {{-7.9444f, -0.0008f, 0.0002f}, {-6.3996f, -0.1963f, 0.6712f}}},
    {"RightHandIndex2", {{-3.2059f, 0.0006f, -0.0002f}, {-3.3023f, 0.4838f, 0.0954f}}},
    {"RightHandIndex3", {{-3.1304f, -0.0001f, 0.0000f}, {-2.5889f, 0.0084f, -0.0067f}}},
    {"RightHandIndex4", {{-2.6321f, 0.0152f, 0.0688f}, {-1.9738f, 0.0584f, 0.1253f}}},
    {"RightHandMiddle", {{-4.0535f, -0.1159f, -0.0076f}, {-2.9684f, -0.2593f, -0.0781f}}},
    {"RightHandMiddle1", {{-7.4539f, -0.0003f, 0.0001f}, {-6.5408f, -0.1021f, 0.5041f}}},
    {"RightHandMiddle2", {{-3.6473f, -0.0000f, 0.0000f}, {-3.2904f, 0.1955f, 0.1253f}}},
    {"RightHandMiddle3", {{-3.1858f, 0.0008f, -0.0000f}, {-2.7647f, 0.2853f, 0.0083f}}},
    {"RightHandMiddle4", {{-2.7666f, -0.0024f, 0.0983f}, {-2.1719f, 0.0511f, 0.0683f}}},
    {"RightHandPinky", {{-3.6739f, -0.0958f, 2.1552f}, {-2.6118f, -0.2397f, 1.9550f}}},
    {"RightHandPinky1", {{-6.4769f, 0.0004f, -0.0001f}, {-5.8038f, -0.2190f, 0.4108f}}},
    {"RightHandPinky2", {{-2.6844f, -0.0007f, -0.0000f}, {-2.6369f, 0.3361f, 0.0856f}}},
    {"RightHandPinky3", {{-2.4978f, -0.0535f, 0.0057f}, {-2.0991f, -0.0856f, 0.0006f}}},
    {"RightHandPinky4", {{-2.1535f, 0.2300f, -0.0154f}, {-1.4882f, 0.2919f, -0.0145f}}},
    {"RightHandThumb", {{-2.0333f, 0.8712f, -0.5988f}, {-0.3340f, 0.1049f, -0.6681f}}},
    {"RightHandThumb1", {{-3.1759f, 0.0004f, -0.0001f}, {-2.3465f, 0.7311f, 0.5581f}}},
    {"RightHandThumb2", {{-4.1112f, -0.0001f, 0.0002f}, {-3.6454f, 0.1157f, 0.1015f}}},
    {"RightHandThumb3", {{-3.1567f, -0.0000f, 0.0002f}, {-3.1091f, -0.0469f, 0.0170f}}},
    {"RightHandThumb4", {{-3.0591f, 0.0016f, -0.0007f}, {-2.5761f, -0.0063f, -0.0838f}}},
    {"RightHandRing", {{-3.8543f, -0.1199f, 0.9972f}, {-2.7813f, -0.2623f, 0.8665f}}},
    {"RightHandRing1", {{-7.2602f, -0.0002f, 0.0000f}, {-6.4192f, -0.1092f, 0.5977f}}},
    {"RightHandRing2", {{-3.0843f, 0.0006f, -0.0000f}, {-2.9769f, -0.1455f, -0.0096f}}},
    {"RightHandRing3", {{-2.5540f, -0.0006f, 0.0000f}, {-2.4501f, 0.3604f, 0.0341f}}},
    {"RightHandRing4", {{-2.6451f, 0.0002f, 0.0017f}, {-1.9146f, 0.1717f, -0.0383f}}},
    {"RightUpLeg", {{-5.9704f, 9.2403f, 1.8855f}, {-6.4797f, 9.3057f, -0.2553f}}},
    {"RightUpLegRoll", {{-21.4665f, -0.0000f, 0.0000f}, {-21.7548f, 0.0000f, 0.0000f}}},
    {"RightLeg", {{-21.4666f, 0.0001f, -0.0000f}, {-21.7547f, -0.0000f, 0.0000f}}},
    {"RightLegRoll", {{-20.2928f, -0.0000f, -0.0003f}, {-18.6276f, -0.0000f, -0.0000f}}},
    {"RightFoot", {{-20.2928f, -0.0000f, -0.0003f}, {-18.6276f, 0.0001f, 0.0000f}}},
    {"RightToeBase", {{-11.7947f, 0.0000f, 4.3992f}, {-10.5380f, -0.4539f, 4.8518f}}},
};

constexpr uint32_t kMagic = 0x0883CC85;     // .blb animation
constexpr uint32_t kPositionTrack = 0x1DC686E0;  // keys of 3 u16 (+ u16), a float time between keys: stride 12
constexpr uint32_t kPositionFloat = 0x1196CFB2;  // keys of 3 floats (+ 4 bytes), a float time between: stride 20
                                                 // (the cover "breathe" idles, 20 Dec 14:43: 0 bones fitted before)
constexpr uint32_t kKeyPrefix = 256;        // compressed bytes hashed per animation

std::atomic<bool> g_on{false};     // a female character is chosen and the list is ready
std::unordered_map<uint64_t, std::string> g_player;  // hash of a player animation's first compressed bytes -> path
std::unordered_map<uint64_t, std::string> g_other;   // every other .blb, for anim_retarget_log
std::atomic<uint32_t> g_done{0}, g_seen{0};

uint64_t Hash(const uint8_t* p, size_t n) {
  uint64_t h = 1469598103934665603ull;  // FNV-1a
  for (size_t i = 0; i < n; ++i) h = (h ^ p[i]) * 1099511628211ull;
  return h;
}

uint32_t Be32(const uint8_t* p) { return uint32_t(p[0]) << 24 | uint32_t(p[1]) << 16 | uint32_t(p[2]) << 8 | p[3]; }
uint16_t Be16(const uint8_t* p) { return uint16_t(p[0] << 8 | p[1]); }

float Length(const float* v) { return std::sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]); }

// quick.bundle's table (tools/bundle_tool.py): "BNDL", version, header + table size, 0, then 01 01 folder, 02 u64
// offset u32 size 01 name file, 03 end of folder. Hashes the player animations' first bytes.
bool LoadPlayerList(const std::filesystem::path& bundle) {
  std::ifstream f(bundle, std::ios::binary);
  if (!f) return false;
  char head[16];
  if (!f.read(head, 16) || std::memcmp(head, "BNDL", 4) != 0) return false;
  uint32_t table_size;
  std::memcpy(&table_size, head + 8, 4);  // little-endian on the PC
  if (table_size < 16 || table_size > (64u << 20)) return false;
  std::vector<uint8_t> t(table_size - 16);
  if (!f.read(reinterpret_cast<char*>(t.data()), t.size())) return false;
  std::vector<std::string> dirs;
  struct Entry { uint64_t offset; uint32_t size; std::string path; bool player; };
  std::vector<Entry> wanted;
  size_t i = 0;
  auto name_at = [&](size_t j, std::string& out) {
    size_t e = j;
    while (e < t.size() && t[e]) ++e;
    out.assign(reinterpret_cast<const char*>(t.data() + j), e - j);
    return e + 1;
  };
  static const std::string prefix = "compiled\\x360\\data\\anims\\player\\";
  while (i < t.size()) {
    const uint8_t tag = t[i];
    if (tag == 1) {
      std::string n;
      i = name_at(i + 2, n);
      dirs.push_back(n);
    } else if (tag == 2) {
      if (i + 14 > t.size()) break;
      uint64_t offset;
      uint32_t size;
      std::memcpy(&offset, &t[i + 1], 8);
      std::memcpy(&size, &t[i + 9], 4);
      std::string n;
      i = name_at(i + 14, n);
      std::string path;
      for (const auto& d : dirs) path += d + "\\";
      path += n;
      std::string lower = path;
      for (char& c : lower) c = char(std::tolower(uint8_t(c)));
      if (!lower.ends_with(".blb") || size <= kKeyPrefix + 8) continue;
      if (lower.starts_with(prefix))
        wanted.push_back({offset, size, path.substr(prefix.size()), true});
      else if (REXCVAR_GET(anim_retarget_log))  // named in the log when skipped
        wanted.push_back({offset, size, path, false});
    } else if (tag == 3) {
      if (!dirs.empty()) dirs.pop_back();
      ++i;
    } else {
      ++i;
    }
  }
  std::vector<uint8_t> buf(kKeyPrefix);
  for (const auto& e : wanted) {
    f.seekg(std::streamoff(e.offset));
    if (!f.read(reinterpret_cast<char*>(buf.data()), kKeyPrefix)) return false;
    (e.player ? g_player : g_other).emplace(Hash(buf.data(), kKeyPrefix), e.path);
  }
  REXLOG_INFO("anim_retarget: {} player animations listed from {}", g_player.size(), bundle.string());
  return !g_player.empty();
}

// One decompressed animation (big-endian): header (15 u32: magic, 0, 0, size, length, bones, name table, then four
// (count, table) track groups: two of events, positions, rotations), bone name offsets, per-track (type, offset)
// tables, tracks of (0, keys, data offset, 0, then per key: 3 u16 position, u16, and a float time between keys).
uint32_t Retarget(uint8_t* d, uint32_t size) {
  if (size < 0x3C || Be32(d) != kMagic || Be32(d + 12) != size) return 0;
  const uint32_t bones = Be32(d + 20), names = Be32(d + 24), count = Be32(d + 44), table = Be32(d + 48);
  if (count != bones || uint64_t(names) + 4ull * bones > size || uint64_t(table) + 8ull * count > size) return 0;
  const auto* hips = &kBones.at("Hips");
  const float hips_k = Length(hips->female) / Length(hips->wesley);
  uint32_t changed = 0;
  for (uint32_t b = 0; b < count; ++b) {
    const uint32_t type = Be32(d + table + 8 * b);
    const bool packed = type == kPositionTrack;
    if (!packed && type != kPositionFloat) continue;
    const uint32_t stride = packed ? 12 : 20, value_size = packed ? 6 : 12;
    const uint32_t name = Be32(d + names + 4 * b), track = Be32(d + table + 8 * b + 4);
    if (name >= size || uint64_t(track) + 16 > size) continue;
    const char* n = reinterpret_cast<const char*>(d + name);
    const size_t len = strnlen(n, size - name);
    const auto it = kBones.find(std::string_view(n, len));
    if (it == kBones.end()) continue;
    const Bone& bone = it->second;
    const uint32_t keys = Be32(d + track + 4);
    if (keys == 0 || uint64_t(track) + 16 + uint64_t(stride) * (keys - 1) + value_size > size) continue;
    const bool is_hips = &bone == hips;
    const float lw = Length(bone.wesley), lf = Length(bone.female);
    const float k = lw > 0.5f ? lf / lw : 1.0f;
    for (uint32_t key = 0; key < keys; ++key) {
      uint8_t* p = d + track + 16 + stride * key;
      for (int a = 0; a < 3; ++a) {
        float v;
        if (packed) {
          v = Be16(p + 2 * a) / 65535.0f * 2000.0f - 1000.0f;
        } else {
          const uint32_t bits = Be32(p + 4 * a);
          std::memcpy(&v, &bits, 4);
          if (v != v) continue;  // NaN: no value
        }
        const float nv = is_hips ? v * hips_k : bone.female[a] + (v - bone.wesley[a]) * k;
        if (packed) {
          const long q = std::lround((nv + 1000.0f) / 2000.0f * 65535.0f);
          const uint16_t u = uint16_t(q < 0 ? 0 : q > 65535 ? 65535 : q);
          p[2 * a] = uint8_t(u >> 8);
          p[2 * a + 1] = uint8_t(u);
        } else {
          uint32_t bits;
          std::memcpy(&bits, &nv, 4);
          p[4 * a] = uint8_t(bits >> 24);
          p[4 * a + 1] = uint8_t(bits >> 16);
          p[4 * a + 2] = uint8_t(bits >> 8);
          p[4 * a + 3] = uint8_t(bits);
        }
      }
    }
    ++changed;
  }
  return changed;
}

}  // namespace

void Install(const std::string& choice) {
  if (choice != "arana" && choice != "cathy" && choice != "caroline") return;
  if (!REXCVAR_GET(anim_retarget)) {
    REXLOG_INFO("anim_retarget: off (--anim_retarget=false)");
    return;
  }
  const std::filesystem::path bundle = std::filesystem::path(REXCVAR_GET(game_data_root)) / "bundles" / "quick.bundle";
  std::thread([bundle] {
    if (LoadPlayerList(bundle)) {
      g_on = true;
    } else {
      REXLOG_WARN("anim_retarget: couldn't read the player animation list from {}; animations left as they are",
                  bundle.string());
    }
  }).detach();
}

uint32_t RetargetForTest(uint8_t* data, uint32_t size) { return Retarget(data, size); }

}  // namespace wwof::anim_retarget

// The game's one-shot zlib decompress: r3 dest, r4 dest size, r5 source, r6 source size.
REX_HOOK_RAW(sub_8254C010) {
  const uint32_t dest = ctx.r3.u32, dest_size = ctx.r4.u32, src = ctx.r5.u32, src_size = ctx.r6.u32;
  using namespace wwof::anim_retarget;
  // The source can be overwritten by the time it returns (decompressing in place isn't done here, but be safe).
  uint64_t key = 0;
  const bool on = g_on.load(std::memory_order_acquire);
  if (on && src_size > kKeyPrefix + 4 && dest_size >= 0x3C) key = Hash(base + src, kKeyPrefix);
  __imp__sub_8254C010(ctx, base);
  if (!on || !key) return;
  uint8_t* d = base + dest;
  if (Be32(d) != kMagic) return;
  const uint32_t seen = ++g_seen;
  const bool log = REXCVAR_GET(anim_retarget_log);
  const auto it = g_player.find(key);
  if (it == g_player.end()) {
    if (log || seen <= 3) {
      const auto other = g_other.find(key);
      REXLOG_INFO("anim_retarget: an animation that isn't the player's: {} ({} bytes, {} bones), left as it is",
                  other != g_other.end() ? other->second : std::string("not listed"), dest_size, Be32(d + 20));
    }
    return;
  }
  const uint32_t bones = Retarget(d, dest_size);
  const uint32_t done = ++g_done;
  if (log || done <= 3 || done % 200 == 0)
    REXLOG_INFO("anim_retarget: player animation {} fitted: {} ({} bones, {} bytes)", done, it->second, bones,
                dest_size);
}
