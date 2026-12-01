// 投稿の表紙の絵（photo_auto.py・post_card.js が使う入口）。12/2〜 新しいHPの空の形＝post_sora.js（同じ spec・同じ出来上がり）。
// 前の光とガラスの形は post_glass_kyu.js（post_card_config.js の look:'kyu' で戻せる）。関西 usagi tools/post_img/glass.js と同じ作り。
const CFG=require('./post_card_config.js');
if(CFG.look==='kyu')require('./post_glass_kyu.js');else{process.env.SORA_RUN='1';require('./post_sora.js')}
