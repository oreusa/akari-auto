// 関東 TOWN NOTE の表紙の絵の設定（post_card.js・post_glass.js が読む）。絵は site/card/ に入れて main へ（page.yml の公開で出る）
// 11/23 オーナー「関東と関西どっちも完璧に」：名前を関西（KANSAI TOWN NOTE）とそろえ、21時台の枠は関西と同じ夜の形に。
const path=require('path');const R=path.join(__dirname,'..');
module.exports={name:'KANTO TOWN NOTE',night:/-(21\d\d|n7|x21)$/,logo:path.join(R,'site','logo.png'),brand:'TOWN NOTE',out:path.join(R,'site','card'),base:'https://kanto.townnote.app/card/',
  // 12/2〜 新しいHPの空の形（post_sora.js）：空は HP の site/shin/sora.js そのもの。look:'kyu' で前の形に戻る（関西 card-config.js と同じ）
  sora:path.join(R,'site','shin','sora.js'),area:'KANTO',region:'関東',sched:'schedule',logoDay:path.join(R,'site','logo-s.png'),logoNight:path.join(R,'site','logo-s-night.png'),root:R,
  // 12/20〜 TOWN NOTE NEWS の形（post_news.js）：字（Zen Kaku Gothic New・Jost）・関東の地図・光る点の地図の範囲
  fonts:path.join(R,'scripts','fonts'),mapgeo:path.join(R,'site','townnotes','kanto.json'),bb:[138.85,34.95,140.55,36.45]};
