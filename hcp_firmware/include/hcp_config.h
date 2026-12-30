// ==========================================================
// HCP — 运行时配置槽位表（B 档 / 配置在 HA 侧）
//   51 个按键 × (显示名, 关联实体)，槽位号 = 下方枚举顺序。
//   HA 侧 input_text（ha/hcp_input_text.yaml）用同名 slug：
//     input_text.hcp_<slug>_name / hcp_<slug>_entity
//   固件在 on_boot 把 51 个默认值（参考工程原名）灌入 cfg_names/cfg_entities，
//   再由 homeassistant text_sensor 的 on_value 覆盖为 HA 侧当前值。
//   空串 = 未绑定 → 屏幕画虚线格并提示。
// ==========================================================
#pragma once
#include <vector>
#include <string>

// 槽位枚举：顺序必须与 ha/hcp_input_text.yaml 中实体出现顺序一致。
enum HcpCfgSlot {
  // 二级功能宫格
  CFG_SCENE_0 = 0, CFG_SCENE_1, CFG_SCENE_2, CFG_SCENE_3, CFG_SCENE_4, CFG_SCENE_5,       // 0-5
  CFG_FUNC_LIGHT_0, CFG_FUNC_LIGHT_1, CFG_FUNC_LIGHT_2, CFG_FUNC_LIGHT_3, CFG_FUNC_LIGHT_4, CFG_FUNC_LIGHT_5, // 6-11
  CFG_FUNC_CURTAIN_0, CFG_FUNC_CURTAIN_1, CFG_FUNC_CURTAIN_2, CFG_FUNC_CURTAIN_3, CFG_FUNC_CURTAIN_4, CFG_FUNC_CURTAIN_5, // 12-17
  CFG_FUNC_CLIMATE_0, CFG_FUNC_CLIMATE_1, CFG_FUNC_CLIMATE_2, CFG_FUNC_CLIMATE_3,          // 18-21
  // 三级灯格：客厅6 餐厅4 主卧6 次卧3 书房3 阳台3 = 25
  CFG_LIGHT_KETING_0,  CFG_LIGHT_KETING_1,  CFG_LIGHT_KETING_2,  CFG_LIGHT_KETING_3,  CFG_LIGHT_KETING_4,  CFG_LIGHT_KETING_5,   // 22-27
  CFG_LIGHT_CANTING_0, CFG_LIGHT_CANTING_1, CFG_LIGHT_CANTING_2, CFG_LIGHT_CANTING_3,                                    // 28-31
  CFG_LIGHT_ZHUWU_0,   CFG_LIGHT_ZHUWU_1,   CFG_LIGHT_ZHUWU_2,   CFG_LIGHT_ZHUWU_3,   CFG_LIGHT_ZHUWU_4,   CFG_LIGHT_ZHUWU_5,     // 32-37
  CFG_LIGHT_CIWO_0,    CFG_LIGHT_CIWO_1,    CFG_LIGHT_CIWO_2,                                                            // 38-40
  CFG_LIGHT_SHUFANG_0, CFG_LIGHT_SHUFANG_1, CFG_LIGHT_SHUFANG_2,                                                        // 41-43
  CFG_LIGHT_YANGTAI_0, CFG_LIGHT_YANGTAI_1, CFG_LIGHT_YANGTAI_2,                                                        // 44-46
  // 音乐
  CFG_PLAYER_MUSIC, CFG_PLAYER_AUDIO,                                                                                    // 47-48
  // R69：餐厅扩为 6 键，新增两键追加在末尾（不重编号已有 49 槽位，兼容已下发 NVS/HA 配置）
  CFG_LIGHT_CANTING_4, CFG_LIGHT_CANTING_5,                                                                             // 49-50
  CFG_COUNT = 51
};

// HA 侧 input_text 的 entity_id 前缀（完整 ID = 前缀 + slug + 后缀）
#define HCP_CFG_ENTITY_PREFIX "input_text.hcp_"
#define HCP_CFG_SUFFIX_NAME   "_name"
#define HCP_CFG_SUFFIX_ENTITY "_entity"

// 默认值（=参考工程原名/实体），顺序与槽位一一对应。
// 固件上电先灌入这些值，保证未连 HA / HA 无覆盖时界面与铁律一致。
static const char *HCP_CFG_DEFAULT_NAME[CFG_COUNT] = {
  "回家","电视","休息","语音","离家","感应",
  "客厅","餐厅","主卧","次卧","书房","阳台",
  "餐厅","书房","主卧","次卧","阳台左","阳台右",
  "客厅","主卧","次卧","书房",
  "客厅灯","灯　带","筒　灯","电视灯","橱柜灯","过道灯",
  "餐厅灯","灯　带","酒柜灯","筒　灯",
  "主卧灯","灯　带","筒　灯","玄关灯","床头灯","主卫灯",
  "次卧灯","床头灯","筒　灯",
  "书房灯","床头灯","台　灯",
  "灯　带","阳台灯","晾衣架",
  "客厅音乐","书房音响",
  "厨房灯","水房灯"
};
static const char *HCP_CFG_DEFAULT_ENTITY[CFG_COUNT] = {
  "button.quick_home","switch.dian_shi_kai_guan","button.quick_rest","switch.voice_auto","button.quick_leave","switch.motion_auto",
  "light.ke_ting_deng_guang","light.can_ting_deng_guang","light.zhu_wo_deng_guang","light.ci_wo_deng_guang","light.shu_fang_deng_guang","light.yang_tai_deng_guang",
  "cover.sonoff_100237ed13","cover.shufang_curtain","cover.lumi_cn_1009897011_hmcn02_s_2_2","cover.ciwo_curtain","cover.ronco_rc120_aef1_curtain","cover.ronco_rc120_aff2_curtain",
  "climate.208907215082288_climate","climate.208907213270301_climate","climate.210006724901473_climate","climate.210006724901502_climate",
  "light.leishi_cn_694931244_eps127_s_2_light","light.ke_ting_deng_dai_switch","light.ke_ting_tong_deng_switch","light.giot_cn_1164944634_v8ssm_s_2_light","light.chu_gui_deng_switch","light.yeelink_cn_1080427331_light3_s_2",
  "light.leishi_cn_675034737_eps127_s_2_light","light.can_ting_deng_dai_switch","light.jiu_gui_deng_switch","light.can_ting_tong_deng_switch",
  "light.leishi_cn_572941863_eps127_s_2_light","light.zhu_wo_deng_dai_switch","light.zhu_wo_tong_deng_switch","light.zhu_wo_xuan_guan_deng","light.tuodi_cn_1200065207_tdssd_s_2_light","light.zhu_wei_deng_guang",
  "light.leishi_cn_672677652_eps127_s_2_light","light.tuodi_cn_1200065230_tdssd_s_2_light","light.ci_wo_tong_deng_switch",
  "light.leishi_cn_672663904_eps127_s_2_light","light.tuodi_cn_1200065997_tdssd_s_2_light","light.yeelink_cn_61869209_lamp1_s_2_light",
  "light.yang_tai_deng_dai_switch","light.mrbond_m33a_a862_light","cover.mrbond_m33a_a862_airer",
  "media_player.esplayer_main","media_player.hifi_usb_audio",
  "light.chu_fang_deng","light.shui_fang_deng_switch"
};

// 把默认值灌入两个 vector（在 on_boot 调用一次）
inline void hcp_cfg_init_defaults(std::vector<std::string> &names, std::vector<std::string> &entities) {
  names.assign(HCP_CFG_DEFAULT_NAME, HCP_CFG_DEFAULT_NAME + CFG_COUNT);
  entities.assign(HCP_CFG_DEFAULT_ENTITY, HCP_CFG_DEFAULT_ENTITY + CFG_COUNT);
}
