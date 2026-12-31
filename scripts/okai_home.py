"""11/10 オーナーOK「いつもの物」（見本 v2）→ /okaimono のはじめの画面。
?k= が無い時に出す：次のセールの帯・いつもの物（この端末に保存）・きょうお得な物・種類ごとの絵のボタン。
初めての人は「いつも買う物をえらぶ」→「◯つで始める」。種類を押すと今までの くらべる画面（?k=）へ。
しるし：値下がり中＝いちばん安い物の値段が、しらべた日の中で今いちばん安く、3%以上下がった（price-history）。
        お得＝しらべた物の平均より25%以上安い（L・kgが混ざる種類は単位がちがうので出さない）。
なくなる日：買った日（本人が入れる）＋いちばん安い物の量÷1か月に使う量（真ん中のボタンの量）。
okai_v4.py が読み込む（JS は v4 の JS の中で動く：C・st・MY・pick・months などを使う）。"""
import json

# 種類ごとの線の絵（24x24）
ICON = {
 "water": '<path d="M10 2.5h4v2.2l1.6 2.3V20a1 1 0 0 1-1 1H9.4a1 1 0 0 1-1-1V7l1.6-2.3z"/><path d="M8.4 11.5h7.2M8.4 16.5h7.2"/>',
 "soda": '<path d="M10 2.5h4v2.2l1.6 2.3V20a1 1 0 0 1-1 1H9.4a1 1 0 0 1-1-1V7l1.6-2.3z"/><circle cx="11" cy="16" r=".9"/><circle cx="13" cy="13" r=".7"/><circle cx="11.5" cy="10.5" r=".6"/>',
 "rice": '<path d="M4 11h16a8 8 0 0 1-16 0z"/><path d="M7 11c.5-2 2.5-3 5-3s4.5 1 5 3"/><path d="M9 21h6"/>',
 "tp": '<ellipse cx="9" cy="7.5" rx="5" ry="3"/><path d="M4 7.5v9c0 1.7 2.2 3 5 3s5-1.3 5-3v-9"/><path d="M14 16.5h6.5v-9H14"/><ellipse cx="9" cy="7.5" rx="1.4" ry=".8"/>',
 "tea": '<path d="M10 2.5h4v2.2l1.6 2.3V20a1 1 0 0 1-1 1H9.4a1 1 0 0 1-1-1V7l1.6-2.3z"/><path d="M12 17c-2-1-2.2-3.6 0-6 2.2 2.4 2 5 0 6z"/><path d="M12 17v-4"/>',
 "coffee": '<path d="M5 9h11v5a5 5 0 0 1-5 5h-1a5 5 0 0 1-5-5z"/><path d="M16 10.5h1.5a2 2 0 0 1 0 4H16"/><path d="M8.5 3.5c-.8 1 .8 2 0 3M12 3.5c-.8 1 .8 2 0 3"/><path d="M4 21h13"/>',
 "detergent": '<path d="M6.5 8h11l1 12.5H5.5z"/><path d="M9 8V4.5h6V8"/><path d="M12 11.5c-1.5 2-2 3-2 3.8a2 2 0 0 0 4 0c0-.8-.5-1.8-2-3.8z"/>',
 "softener": '<path d="M6.5 8h11l1 12.5H5.5z"/><path d="M9 8l1-3.5h4L15 8"/><path d="M9 15c1-1.2 2-1.2 3 0s2 1.2 3 0"/>',
 "shampoo": '<path d="M7.5 10h9v9.5a1.5 1.5 0 0 1-1.5 1.5H9a1.5 1.5 0 0 1-1.5-1.5z"/><path d="M10 10V7.5h4V10M12 7.5V5h4"/><path d="M10.5 14.5h3"/>',
 "bodysoap": '<path d="M7.5 10h9v9.5a1.5 1.5 0 0 1-1.5 1.5H9a1.5 1.5 0 0 1-1.5-1.5z"/><path d="M10 10V7.5h4V10M12 7.5V5h4"/><circle cx="11" cy="15" r="1.4"/><circle cx="13.6" cy="16.8" r=".9"/>',
 "dish": '<rect x="4" y="13" width="11" height="6" rx="1.5"/><path d="M4 16h11"/><path d="M18 4c-1.6 2.2-2.2 3.4-2.2 4.3a2.2 2.2 0 0 0 4.4 0c0-.9-.6-2.1-2.2-4.3z"/>',
 "tissue": '<path d="M3.5 11h17v8.5h-17z"/><path d="M9 11c0-3 1.5-5.2 3-6.3 1.5 1.1 3 3.3 3 6.3"/>',
 "diaper": '<path d="M3.5 7h17l-2 6.2c-1.1 3.8-4 5.8-6.5 5.8s-5.4-2-6.5-5.8z"/><path d="M3.5 7l4.5 3.2M20.5 7L16 10.2"/>',
 "wipes": '<rect x="3.5" y="7" width="17" height="11" rx="3"/><path d="M8.5 10h7v2.5h-7z"/>',
 "trash": '<path d="M6 9.5h12l-1 11H7z"/><path d="M8 9.5c0-2 1.5-3 4-3s4 1 4 3"/><path d="M10.5 6.5L9.5 4M13.5 6.5l1-2.5"/>',
 "battery": '<rect x="8" y="5" width="8" height="15.5" rx="1.5"/><path d="M10.5 3h3v2h-3z"/><path d="M12 10v4M10 12h4"/>',
 "mask": '<path d="M5.5 8.5h13v6a3 3 0 0 1-3 3h-7a3 3 0 0 1-3-3z"/><path d="M5.5 10H4a2 2 0 0 0 0 4h1.5M18.5 10H20a2 2 0 0 1 0 4h-1.5"/><path d="M8 11.5h8M8 14h8"/>',
 "pasta": '<path d="M4 12h16a8 8 0 0 1-16 0z"/><path d="M8 12c0-2 1-2 1-4s-1-2-1-4M11.5 12c0-2 1-2 1-4s-1-2-1-4M15 12c0-2 1-2 1-4"/>',
 "beans": '<ellipse cx="12" cy="12" rx="5.5" ry="7.5" transform="rotate(35 12 12)"/><path d="M8.2 16.5c3-2 1.5-6.5 7.6-9"/>',
 "dogfood": '<path d="M8.6 8.6l6.8 6.8"/><circle cx="6.6" cy="8.4" r="2"/><circle cx="8.4" cy="6.6" r="2"/><circle cx="15.6" cy="17.4" r="2"/><circle cx="17.4" cy="15.6" r="2"/>',
 "catfood": '<path d="M4.5 13.5a7.5 5 0 0 0 15 0z"/><path d="M8 13.5l1-5 2 1.8h2l2-1.8 1 5"/>',
 "greentea": '<path d="M12 20c-4-3-6.5-6.5-6-11 3.5-.5 6.5 1.5 6 5.5"/><path d="M12 20c4-3 6.5-6.5 6-11-3.5-.5-6.5 1.5-6 5.5"/><path d="M12 20V10"/>',
 "mugicha": "<path d=\"M10 2.5h4v2.2l1.6 2.3V20a1 1 0 0 1-1 1H9.4a1 1 0 0 1-1-1V7l1.6-2.3z\"/><path d=\"M8.4 11.5h7.2M8.4 16.5h7.2\"/><path d=\"M12 12.8v2.4\"/>",
 "sports": "<path d=\"M10 2.5h4v2.2l1.6 2.3V20a1 1 0 0 1-1 1H9.4a1 1 0 0 1-1-1V7l1.6-2.3z\"/><path d=\"M8.4 12l7.2-2.5M8.4 16l7.2-2.5\"/>",
 "cola": "<path d=\"M9.5 2.5h5M10 2.5v3c-1.6 1.2-2 2.6-2 4.5v10a1 1 0 0 0 1 1h6a1 1 0 0 0 1-1V10c0-1.9-.4-3.3-2-4.5v-3\"/><path d=\"M11 13.5h.01M13 16h.01M12.5 11.5h.01\"/>",
 "vjuice": "<path d=\"M7 7l2-4h6l2 4v13.5H7z\"/><path d=\"M7 7h10\"/><path d=\"M12 17c-2-1-2.5-3-1.5-5 1.5.5 2.5 2 1.5 5zM12 17c1.5-1.5 3-1.5 3.5-1\"/>",
 "soymilk": "<path d=\"M7 7l2-4h6l2 4v13.5H7z\"/><path d=\"M7 7h10\"/><ellipse cx=\"12\" cy=\"14\" rx=\"2.2\" ry=\"3\" transform=\"rotate(25 12 14)\"/>",
 "noodle": "<path d=\"M4 12h16a8 8 0 0 1-16 0z\"/><path d=\"M7 12V5M10 12V4M13 12V4M16 12V5\"/>",
 "oatmeal": "<path d=\"M4 12h16a8 8 0 0 1-16 0z\"/><path d=\"M8 9.5l1-1M11 9l1 .8M14.5 9.5l1-1M10 6.5l.8.8M13.5 6l.8.8\"/>",
 "nuts": "<path d=\"M12 4c3.5 0 6 2.6 6 6.2 0 4.6-3.2 9.8-6 9.8s-6-5.2-6-9.8C6 6.6 8.5 4 12 4z\"/><path d=\"M12 4v16\"/>",
 "instcoffee": "<path d=\"M7 7.5h10v11.5a1.5 1.5 0 0 1-1.5 1.5h-7A1.5 1.5 0 0 1 7 19z\"/><path d=\"M6.5 4h11v3.5h-11z\"/><path d=\"M9.5 12.5h5v4h-5z\"/>",
 "sugar": "<path d=\"M5 9l7-4 7 4v8l-7 4-7-4z\"/><path d=\"M5 9l7 4 7-4M12 13v8\"/>",
 "flour": "<path d=\"M6 7.5c0-2 1.5-3 6-3s6 1 6 3V20a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1z\"/><path d=\"M12 10v7M12 13l-2-2M12 13l2-2M12 16l-2-2M12 16l2-2\"/>",
 "soy": "<path d=\"M10.5 2.5h3v3c2.5 1.5 3.5 3.5 3.5 6V20a1 1 0 0 1-1 1H8a1 1 0 0 1-1-1v-8.5c0-2.5 1-4.5 3.5-6z\"/><path d=\"M7 14h10\"/>",
 "oil": "<path d=\"M10.5 2.5h3v2.5l1.5 1.5V20a1 1 0 0 1-1 1h-4a1 1 0 0 1-1-1V6.5l1.5-1.5z\"/><path d=\"M12 11c-1.4 1.8-1.8 2.8-1.8 3.6a1.8 1.8 0 0 0 3.6 0c0-.8-.4-1.8-1.8-3.6z\"/>",
 "bleach": "<path d=\"M9 2.5h4v2.5h2.5a1.5 1.5 0 0 1 1.5 1.5V20a1 1 0 0 1-1 1H8a1 1 0 0 1-1-1V8z\"/><path d=\"M10 13.5l1.5 1.5 3-3.5\"/>",
 "toiletclean": "<path d=\"M9 2.5h5l2 3.5h-3v1.5h1.5a1.5 1.5 0 0 1 1.5 1.5V20a1 1 0 0 1-1 1H9a1 1 0 0 1-1-1V9a1.5 1.5 0 0 1 1.5-1.5H11V6z\"/><path d=\"M10 14.5c1.5 1 2.5 1 4 0\"/>",
 "alcohol": "<path d=\"M10 2.5h4v3h-4z\"/><path d=\"M8 7.5h8v12a1.5 1.5 0 0 1-1.5 1.5h-5A1.5 1.5 0 0 1 8 19.5z\"/><path d=\"M12 11.5v5M9.5 14h5\"/>",
 "conditioner": "<path d=\"M7.5 10h9v9.5a1.5 1.5 0 0 1-1.5 1.5H9a1.5 1.5 0 0 1-1.5-1.5z\"/><path d=\"M10 10V7.5h4V10M12 7.5V4\"/><path d=\"M10 14c1-1 3-1 4 0M10 17c1-1 3-1 4 0\"/>",
 "handsoap": "<path d=\"M7.5 11h9v8.5a1.5 1.5 0 0 1-1.5 1.5H9a1.5 1.5 0 0 1-1.5-1.5z\"/><path d=\"M10.5 11V8h3v3M12 8V5.5h4\"/><circle cx=\"18.5\" cy=\"8\" r=\"1\"/>",
 "mouthwash": "<path d=\"M9 2.5h6v3H9z\"/><path d=\"M8 5.5h8l1 3V20a1 1 0 0 1-1 1H8a1 1 0 0 1-1-1V8.5z\"/><path d=\"M7 13c2 1 3-1 5 0s3 1 5 0\"/>",
 "toothpaste": "<path d=\"M5 8.5h10l4 3.5-4 3.5H5z\"/><path d=\"M19 12h1.5M8 8.5v7M5 8.5c-1 1-1 6 0 7\"/>",
 "toothbrush": "<path d=\"M3.5 18.5l11-11\"/><path d=\"M14.5 7.5l2-2 3 3-2 2z\"/><path d=\"M15.5 4.5l1-1M18.5 4.5l1 1M19.5 7.5l1 1\"/>",
 "menbou": "<path d=\"M6.5 17.5l11-11\"/><ellipse cx=\"18.3\" cy=\"5.7\" rx=\"1.6\" ry=\"2.4\" transform=\"rotate(45 18.3 5.7)\"/><ellipse cx=\"5.7\" cy=\"18.3\" rx=\"1.6\" ry=\"2.4\" transform=\"rotate(45 5.7 18.3)\"/>",
 "napkin": "<path d=\"M8 4.5h8a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2v-11a2 2 0 0 1 2-2z\"/><path d=\"M9.5 8c1.5-1 3.5-1 5 0v8c-1.5 1-3.5 1-5 0z\"/>",
 "adultdiaper": "<path d=\"M3.5 7h17l-2 6.2c-1.1 3.8-4 5.8-6.5 5.8s-5.4-2-6.5-5.8z\"/><path d=\"M3.5 7l4.5 3.2M20.5 7L16 10.2\"/><path d=\"M10 13.5h4\"/>",
 "wettissue": "<rect x=\"3.5\" y=\"7\" width=\"17\" height=\"11\" rx=\"3\"/><path d=\"M8.5 10h7v2.5h-7z\"/><path d=\"M12 3.5c-1 1.4-1.4 2-1.4 2.6a1.4 1.4 0 0 0 2.8 0c0-.6-.4-1.2-1.4-2.6z\"/>",
 "trash70": "<path d=\"M5 9h14l-1.2 12H6.2z\"/><path d=\"M7.5 9c0-2.3 1.8-3.5 4.5-3.5s4.5 1.2 4.5 3.5\"/><path d=\"M10.5 5.5L9.5 3M13.5 5.5l1-2.5\"/><path d=\"M9 14h6\"/>",
 "freezer": "<rect x=\"4.5\" y=\"5.5\" width=\"15\" height=\"14.5\" rx=\"1.5\"/><path d=\"M4.5 9h15\"/><path d=\"M12 12v5M9.8 13.2l4.4 2.6M14.2 13.2l-4.4 2.6\"/>",
 "gloves": "<path d=\"M8 21v-5l-2.5-4.5a1.2 1.2 0 0 1 2-1.3L9 12V5a1.2 1.2 0 0 1 2.4 0v5V4a1.2 1.2 0 0 1 2.4 0v6V5a1.2 1.2 0 0 1 2.4 0v5.5V7a1.2 1.2 0 0 1 2.3 0v8l-1.5 6z\"/>",
 "kairo": "<rect x=\"5\" y=\"4.5\" width=\"14\" height=\"16\" rx=\"2.5\"/><path d=\"M9.5 9.5c0 1.3 1 1.3 1 2.6s-1 1.3-1 2.6M13.5 9.5c0 1.3 1 1.3 1 2.6s-1 1.3-1 2.6\"/>",
 "battery4": "<rect x=\"9\" y=\"5\" width=\"6\" height=\"15.5\" rx=\"1.2\"/><path d=\"M11 3h2v2h-2z\"/><path d=\"M12 10v4M10.5 12h3\"/>",
 "catlitter": "<path d=\"M4 11h16l-1.5 9.5h-13z\"/><path d=\"M8 11l1-4.5 2 1.8h2l2-1.8 1 4.5\"/><path d=\"M8 15h.01M12 16.5h.01M15.5 14.5h.01\"/>",
 "petsheet": "<rect x=\"4\" y=\"5\" width=\"16\" height=\"14\" rx=\"1.5\"/><circle cx=\"12\" cy=\"13.5\" r=\"2\"/><circle cx=\"9\" cy=\"10\" r=\"1\"/><circle cx=\"12\" cy=\"8.8\" r=\"1\"/><circle cx=\"15\" cy=\"10\" r=\"1\"/>",
 "powdermilk": "<path d=\"M6 7.5h12v12a1.5 1.5 0 0 1-1.5 1.5h-9A1.5 1.5 0 0 1 6 19.5z\"/><path d=\"M5.5 4h13v3.5h-13z\"/><path d=\"M10.5 11.5h3v1.5l1 1.5v3.5h-5v-3.5l1-1.5z\"/>",
 "protein": "<path d=\"M7 8.5h10l-1 12H8z\"/><path d=\"M8 5h8v3.5H8z\"/><path d=\"M10 13h4M10 16h4\"/>",
 "sesameoil": "<path d=\"M10.5 2.5h3v2.5l1.5 1.5V20a1 1 0 0 1-1 1h-4a1 1 0 0 1-1-1V6.5l1.5-1.5z\"/><ellipse cx=\"12\" cy=\"13.5\" rx=\"1.2\" ry=\"1.8\"/><ellipse cx=\"12\" cy=\"17\" rx=\"1\" ry=\"1.4\"/>",
 "olive": "<path d=\"M10.5 2.5h3v2.5l1.5 1.5V20a1 1 0 0 1-1 1h-4a1 1 0 0 1-1-1V6.5l1.5-1.5z\"/><ellipse cx=\"12\" cy=\"14.5\" rx=\"1.6\" ry=\"2.3\" transform=\"rotate(25 12 14.5)\"/><path d=\"M13 12.5l1.5-1.5\"/>",
 "vinegar": "<path d=\"M10.5 2.5h3v3c2.5 1.5 3.5 3.5 3.5 6V20a1 1 0 0 1-1 1H8a1 1 0 0 1-1-1v-8.5c0-2.5 1-4.5 3.5-6z\"/><path d=\"M9.5 14.5h5M9.5 17h5\"/>",
 "mirin": "<path d=\"M10.5 2.5h3v3c2.5 1.5 3.5 3.5 3.5 6V20a1 1 0 0 1-1 1H8a1 1 0 0 1-1-1v-8.5c0-2.5 1-4.5 3.5-6z\"/><path d=\"M12 12.5l.9 1.8 2 .3-1.4 1.4.3 2-1.8-.9-1.8.9.3-2-1.4-1.4 2-.3z\"/>",
 "ryorishu": "<path d=\"M9.5 2.5h5v3l2 3V20a1 1 0 0 1-1 1h-7a1 1 0 0 1-1-1V8.5l2-3z\"/><path d=\"M9.5 12h5v5h-5z\"/>",
 "mayo": "<path d=\"M9 7.5h6l1.5 3v8.5A2 2 0 0 1 14.5 21h-5A2 2 0 0 1 7.5 19v-8.5z\"/><path d=\"M10.5 7.5V5h3v2.5M11.2 5l.8-2.5.8 2.5\"/>",
 "miso": "<path d=\"M5 9h14l-1.2 11a1 1 0 0 1-1 .9H7.2a1 1 0 0 1-1-.9z\"/><path d=\"M4.5 6.5h15V9h-15z\"/><path d=\"M9 14c1.5-1.3 4.5-1.3 6 0\"/>",
 "curry": "<rect x=\"4\" y=\"6\" width=\"16\" height=\"12\" rx=\"1.5\"/><path d=\"M4 10h16M9.3 10v8M14.7 10v8\"/>",
 "dishwasher": "<rect x=\"4.5\" y=\"3.5\" width=\"15\" height=\"17\" rx=\"1.5\"/><path d=\"M4.5 7.5h15\"/><circle cx=\"12\" cy=\"14\" r=\"3.5\"/><path d=\"M7 5.5h.01M9.5 5.5h.01\"/>",
 "kbleach": "<path d=\"M9 2.5h4v2.5h2.5a1.5 1.5 0 0 1 1.5 1.5V20a1 1 0 0 1-1 1H8a1 1 0 0 1-1-1V8z\"/><path d=\"M10 15h4M10 12.5h4\"/>",
 "wrap": "<rect x=\"3\" y=\"8.5\" width=\"18\" height=\"7\" rx=\"1.5\"/><path d=\"M3 12h18\"/><path d=\"M7 15.5l-1.5 4.5h13L17 15.5\"/>",
 "foil": "<rect x=\"3\" y=\"8.5\" width=\"18\" height=\"7\" rx=\"1.5\"/><path d=\"M6 8.5l1-4h10l1 4\"/><path d=\"M9 12h6\"/>",
 "cooksheet": "<rect x=\"3\" y=\"8.5\" width=\"18\" height=\"7\" rx=\"1.5\"/><path d=\"M5 15.5v4.5h14v-4.5\"/><path d=\"M9 18h6\"/>",
 "papercup": "<path d=\"M6 5h12l-1.6 15.5H7.6z\"/><path d=\"M5.5 5h13\"/><path d=\"M7 10h10\"/>",
 "paperplate": "<ellipse cx=\"12\" cy=\"13\" rx=\"9\" ry=\"5\"/><ellipse cx=\"12\" cy=\"12.5\" rx=\"5.5\" ry=\"2.8\"/>",
 "powderdet": "<path d=\"M5 7.5h14v12a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 5 19.5z\"/><path d=\"M9 7.5V5h6v2.5\"/><path d=\"M9 13h.01M12 12h.01M15 13h.01M10.5 15.5h.01M13.5 15.5h.01\"/>",
 "gelball": "<circle cx=\"9\" cy=\"14\" r=\"4\"/><circle cx=\"15.5\" cy=\"10\" r=\"3.5\"/><path d=\"M7 13c1 1.2 3 1.2 4 0M14 9.3c.8 1 2.2 1 3 0\"/>",
 "bathclean": "<path d=\"M3.5 12h17v2.5a5 5 0 0 1-5 5h-7a5 5 0 0 1-5-5z\"/><path d=\"M6 12V6a2 2 0 0 1 4 0\"/><path d=\"M7 19.5l-1 1.5M17 19.5l1 1.5\"/>",
 "fabreeze": "<path d=\"M9 9h6v11a1 1 0 0 1-1 1h-4a1 1 0 0 1-1-1z\"/><path d=\"M10 9V6h3.5l2 1.5H13V9\"/><path d=\"M18 5.5h.01M19.5 7.5h.01M18 9.5h.01\"/>",
 "jusou": "<path d=\"M6 7.5c0-2 1.5-3 6-3s6 1 6 3V20a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1z\"/><path d=\"M9 13.5h6M9 16.5h6\"/><circle cx=\"12\" cy=\"10.5\" r=\".6\"/>",
 "citric": "<circle cx=\"12\" cy=\"12.5\" r=\"7\"/><path d=\"M12 5.5v14M5 12.5h14M7 7.5l10 10M17 7.5l-10 10\"/>",
 "floorsheet": "<path d=\"M4 19.5h16l-2-5H6z\"/><path d=\"M12 14.5L16 3\"/>",
 "copypaper": "<path d=\"M7 3.5h7.5l3.5 3.5v13.5H7z\"/><path d=\"M14.5 3.5V7H18\"/><path d=\"M9.5 11h6M9.5 14h6M9.5 17h4\"/>",
 "floss": "<rect x=\"6\" y=\"6\" width=\"12\" height=\"13\" rx=\"3\"/><path d=\"M6 10h12\"/><path d=\"M12 6V3\"/>",
 "interdental": "<path d=\"M5 19L15 9\"/><path d=\"M15 9l3.5-3.5M16.5 5l2.5 2.5M15.5 6.5l2 2\"/>",
 "cottonpad": "<circle cx=\"9\" cy=\"10\" r=\"5\"/><circle cx=\"15\" cy=\"14\" r=\"5\"/>",
 "contactsol": "<path d=\"M9 2.5h6v3H9z\"/><path d=\"M8 5.5h8l1 3V20a1 1 0 0 1-1 1H8a1 1 0 0 1-1-1V8.5z\"/><path d=\"M9.5 14.5a2.5 2.5 0 0 0 5 0\"/>",
 "longmilk": "<path d=\"M7 7l2-4h6l2 4v13.5H7z\"/><path d=\"M7 7h10\"/><path d=\"M9 13c1-1 2-1 3 0s2 1 3 0\"/>",
 "amazake": "<path d=\"M5 9h14a7 7 0 0 1-14 0z\"/><path d=\"M9 6c0-1.3 1-1.3 1-2.5M13 6c0-1.3 1-1.3 1-2.5\"/><path d=\"M8 20h8\"/>",
 "chips": "<path d=\"M6 3.5h12l-1 3 1 3-1 3 1 3-1 3 1 2.5H6l1-2.5-1-3 1-3-1-3 1-3z\"/><ellipse cx=\"12\" cy=\"12\" rx=\"2.5\" ry=\"2\"/>",
 "cupnoodle": "<path d=\"M5.5 7h13l-1.5 13.5H7z\"/><path d=\"M5 7h14\"/><path d=\"M9 4l1 3M14 3.5l-.5 3.5\"/><path d=\"M7 11.5h10\"/>",
 "dogtreat": "<path d=\"M6.5 9.5a2 2 0 1 1 2-3.5l7 7a2 2 0 1 1-3.5 2 2 2 0 1 1-2-3.5 2 2 0 1 1-3.5-2z\"/><path d=\"M14 6.5l3.5 3.5\"/>",
 "churu": "<path d=\"M8 3.5h8v3l-1.5 14h-5L8 6.5z\"/><path d=\"M8 6.5h8\"/><path d=\"M10 12l1 1.5 1-1.5 1 1.5 1-1.5\"/>"
}
ORDER = ["water", "soda", "rice", "tp", "tea", "coffee", "detergent", "softener", "shampoo", "bodysoap", "dish",
         "tissue", "diaper", "wipes", "trash", "battery", "mask", "pasta", "beans", "greentea", "dogfood", "catfood", "protein", "mugicha", "sports", "cola", "vjuice", "soymilk", "noodle", "oatmeal", "nuts", "instcoffee", "sugar", "flour", "soy", "oil", "bleach", "toiletclean", "alcohol", "conditioner", "handsoap", "mouthwash", "toothpaste", "toothbrush", "menbou", "napkin", "adultdiaper", "wettissue", "trash70", "freezer", "gloves", "kairo", "battery4", "catlitter", "petsheet", "powdermilk", "sesameoil", "olive", "vinegar", "mirin", "ryorishu", "mayo", "miso", "curry", "dishwasher", "kbleach", "wrap", "foil", "cooksheet", "papercup", "paperplate", "powderdet", "gelball", "bathclean", "fabreeze", "jusou", "citric", "floorsheet", "copypaper", "floss", "interdental", "cottonpad", "contactsol", "longmilk", "amazake", "chips", "cupnoodle", "dogtreat", "churu"]

CSS = """
#okh{max-width:520px;margin:0 auto 10px;color:#1C1C1C}
#okh .en{font-family:Jost,sans-serif;letter-spacing:.18em;font-size:10px;color:#8A8A8E}
#okh .oh-st{display:flex;flex-wrap:wrap;align-items:center;gap:2px 10px;margin:8px 16px 0;padding:9px 12px;border-radius:12px;background:#F4F4F6;font-size:11.5px;color:#55555A}
#okh .oh-st .en{color:#1C1C1C}
#okh .oh-st a{margin-left:auto;color:#1C1C1C;text-decoration:none;font-weight:700}#okh .oh-st a b{color:#B3261E;margin-left:4px}
#okh .oh-h2{display:flex;align-items:baseline;gap:8px;margin:20px 16px 8px;font-family:"Shippori Mincho",serif;font-weight:600;font-size:17px;letter-spacing:.06em}
#okh .oh-h2 small{font-family:"Zen Kaku Gothic New",sans-serif;font-size:11.5px;color:#8A8A8E;font-weight:500;letter-spacing:0}
#okh .oh-h2 a{margin-left:auto;font:700 13px "Zen Kaku Gothic New",sans-serif;color:#1C1C1C;text-decoration:none;border-bottom:1px solid #1C1C1C;letter-spacing:0}
#okh .oh-bd{display:flex;flex-direction:column;gap:8px;margin:0 16px}
#okh .oh-it{position:relative;display:flex;align-items:center;gap:12px;padding:10px 10px 10px 12px;border:1px solid #E6E6E8;border-radius:14px;background:#fff;overflow:hidden}
#okh .oh-it:before{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;background:#C9C9CE}
#okh .oh-it.buy:before{background:#1F7A4D}#okh .oh-it.deal:before{background:#2F5E9E}
#okh .oh-ph{position:relative;flex:none;width:68px;height:68px;padding:0;border:0;background:none;cursor:pointer}
#okh .oh-ph img{width:68px;height:68px;object-fit:cover;border-radius:10px;border:1px solid #F0F0F2;display:block}
#okh .oh-ph .oh-ic{position:absolute;right:-6px;bottom:-6px;width:26px;height:26px}
#okh .oh-ic{display:grid;place-items:center;border-radius:50%;border:1px solid #E6E6E8;background:#fff}
#okh .oh-ic svg,#okh .oh-tl svg{fill:none;stroke:#1C1C1C;stroke-width:1.3;stroke-linecap:round;stroke-linejoin:round}
#okh .oh-ph .oh-ic svg{width:16px;height:16px}
#okh .oh-b{flex:1;min-width:0;display:flex;flex-direction:column;gap:2px;padding:0;border:0;background:none;text-align:left;font:inherit;color:inherit;cursor:pointer}
#okh .oh-t{display:flex;flex-wrap:wrap;align-items:center;gap:2px 6px}#okh .oh-t b{font-size:14.5px;white-space:nowrap}
#okh .oh-sg{flex:none;white-space:nowrap;font-style:normal;font-size:11px;font-weight:700;padding:2px 8px;border-radius:99px;background:#F0F0F2;color:#55555A}
#okh .buy .oh-sg{background:#E6F3EC;color:#1F7A4D}#okh .deal .oh-sg{background:#E8EEF7;color:#2F5E9E}
#okh .oh-pz{font-size:11.5px}#okh .oh-pz b{font:500 22px Jost,sans-serif;letter-spacing:-.01em}
#okh .oh-pz small{margin-left:6px;font-size:11px;color:#6A6A6E}
#okh .buy .oh-pz small{color:#1F7A4D;font-weight:700}#okh .deal .oh-pz small{color:#2F5E9E;font-weight:700}
#okh .oh-nm{font-size:10.5px;color:#8A8A8E;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#okh .oh-lf{margin-left:auto;font-size:11px;white-space:nowrap;color:#6A6A6E;padding:0;border:0;background:none;font-family:inherit;cursor:pointer}
#okh .oh-lf.low{color:#B3261E;font-weight:700}#okh .oh-lf.set{border-bottom:1px dashed #8A8A8E}
#okh .oh-go{flex:none;width:58px;padding:9px 0;border-radius:12px;background:#1C1C1C;color:#fff;font-size:11px;font-weight:700;line-height:1.35;text-align:center;text-decoration:none}
#okh .buy .oh-go{background:#1F7A4D}#okh .deal .oh-go{background:#2F5E9E}
#okh .oh-sum{margin:10px 16px 0;padding:14px;border-radius:16px;background:#F4F4F6;font-size:14px}
#okh .oh-sum small{display:block;font-size:11.5px;color:#6A6A6E;margin-top:2px}
#okh .oh-two{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:10px}
#okh .oh-two button{padding:10px 4px;border:1px solid #D6D6DA;border-radius:12px;background:#fff;font:700 12px "Zen Kaku Gothic New",sans-serif;color:#1C1C1C;white-space:nowrap;cursor:pointer}
#okh .oh-two button[disabled]{color:#9A9A9E}
#okh .oh-help{margin:8px 0 0;font-size:12px;line-height:1.7;color:#4A4A4E}
#okh .oh-tls{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:0 16px}
#okh .oh-tl{position:relative;display:flex;flex-direction:column;align-items:center;gap:4px;padding:11px 2px 8px;border:1px solid #E6E6E8;border-radius:14px;background:#fff;font:500 11px "Zen Kaku Gothic New",sans-serif;color:#1C1C1C;line-height:1.25;cursor:pointer}
#okh .oh-tl svg{width:24px;height:24px;stroke-width:1.2}
#okh .oh-tl[aria-pressed="true"]{border-color:#1C1C1C;box-shadow:inset 0 0 0 1px #1C1C1C}
#okh .oh-tl[aria-pressed="true"]:after{content:"✓";position:absolute;top:3px;right:6px;font-size:11px;font-weight:700}
#okh .oh-pk{margin:14px 16px 0;padding:18px 14px 14px;border:1px solid #E6E6E8;border-radius:18px;text-align:center}
#okh .oh-pk h2{margin:0;font-family:"Shippori Mincho",serif;font-weight:600;font-size:21px;line-height:1.5;letter-spacing:.08em}
#okh .oh-pk p{margin:8px 0 14px;font-size:12.5px;line-height:1.7;color:#4A4A4E}
#okh .oh-pk .oh-tls{margin:0}
#okh .oh-start{position:sticky;bottom:calc(84px + env(safe-area-inset-bottom));z-index:5;display:block;width:100%;margin:14px 0 0;padding:14px;border:0;border-radius:99px;background:#1C1C1C;color:#fff;font:700 14.5px "Zen Kaku Gothic New",sans-serif;letter-spacing:.06em;box-shadow:0 6px 18px rgba(0,0,0,.18);cursor:pointer}
#okh .oh-start[disabled]{background:#B8B8BC;box-shadow:none}
#okh .oh-note{margin:16px 16px 0;font-size:11.5px;line-height:1.7;color:#8A8A8E}
#okh .oh-date{position:absolute;opacity:0;width:1px;height:1px;pointer-events:none}
.v4 .hd .kic{flex:none;width:40px;height:40px;border-radius:50%;border:1px solid #E6E6E8;display:flex;align-items:center;justify-content:center;align-self:center}
.v4 .hd .kic svg{width:22px;height:22px;fill:none;stroke:#1C1C1C;stroke-width:1.5;stroke-linecap:round;stroke-linejoin:round}
.v4 .hd h2{flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:19px!important;letter-spacing:.04em}.v4 .hd .st{border:1px solid #1C1C1C!important;border-radius:99px;padding:6px 11px!important;color:#1C1C1C!important;font-weight:700;font-size:12px!important;flex:none}.v4 .hd{align-items:center!important}
.v4 .vd{margin:12px 16px 0;padding:14px;border-radius:16px;background:#F4F4F6}
.v4 .vd.buy{background:#EEF6F1}.v4 .vd.deal{background:#EEF2F9}
.v4 .vd i{font-style:normal;font-size:11px;font-weight:700;padding:3px 9px;border-radius:99px;background:#fff;color:#4A4A4E}
.v4 .vd.buy i{color:#1F7A4D}.v4 .vd.deal i{color:#2F5E9E}
.v4 .vd p{margin:8px 0 0;font-size:13.5px;line-height:1.75}.v4 .vd b{font-family:Jost,sans-serif;font-size:19px;font-weight:500}
.v4 .bgw{margin:12px 16px 0;padding:12px 10px 6px;border:1px solid #E6E6E8;border-radius:16px}
.v4 .bgw .en{margin:0 4px;font:500 10px Jost,"Zen Kaku Gothic New",sans-serif;letter-spacing:.12em;color:#8A8A8E}
.v4 .bgw .gn{margin:0 4px;font-size:10.5px;color:#8A8A8E;text-align:right}
.v4 .bg{display:block;width:100%;height:auto;fill:none;stroke:#1F7A4D;stroke-width:1.6}.v4 .bg circle{fill:#fff;stroke-width:1.4}
.v4 .bg text{stroke:none;fill:#8A8A8E;font:10px Jost,sans-serif;text-anchor:middle}.v4 .bg text.v{text-anchor:start;fill:#1C1C1C;font-size:11px}.v4 .bg text.e{text-anchor:end;fill:#1F7A4D;font-weight:600}
.v4 .rkl{list-style:none;margin:8px 16px 0;padding:0;border-top:1px solid #E6E6E8}
.v4 .rkl li{border-bottom:1px solid #E6E6E8}.v4 .rkl li.gap{text-align:center;color:#8A8A8E;padding:2px 0;font-size:12px}
.v4 .rkl a{display:flex;align-items:center;gap:10px;padding:12px 0;color:inherit;text-decoration:none}
.v4 .rkl .no{flex:none;width:20px;font:500 15px Jost,sans-serif;color:#8A8A8E;text-align:center}
.v4 .rkl li:first-child .no{color:#1F7A4D}
.v4 .rkl img,.v4 .rkl .ph{flex:none;width:62px;height:62px;object-fit:contain;border-radius:10px;border:1px solid #F0F0F2;background:#fff}
.v4 .rkl .tx{flex:1;min-width:0}.v4 .rkl p{margin:0}
.v4 .rkl .nm{font-size:12px;line-height:1.45;overflow:hidden;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}
.v4 .rkl .pz{margin-top:3px;font-size:11px}.v4 .rkl .pz b{font:500 19px Jost,sans-serif}.v4 .rkl .pz span{color:#6A6A6E}
.v4 .rkl .sh{margin-top:1px;font-size:10.5px;color:#8A8A8E}
.v4 .rkl .sp{font-size:10.5px;font-weight:700;color:#8F5E00}.v4 .rkl .sm{font-size:10.5px;font-weight:700;color:#B3261E}
.v4 .rkl .go{flex:none;padding:9px 15px;border-radius:99px;background:#1C1C1C;color:#fff;font-size:12px;font-weight:700}
.v4 .rb{display:inline-block;font-size:10px;font-weight:700;color:#A0522D;border:1px solid #E4C9B8;border-radius:99px;padding:0 6px;margin-right:4px;vertical-align:1px}
.v4 .rbn,.v4 .rkn{margin:8px 16px 0;font-size:11.5px;color:#6A6A6E}
.v4 .rkm{display:block;margin:12px 16px 0;width:calc(100% - 32px);padding:12px;border-radius:99px;border:1px solid #1C1C1C;background:#fff;font:700 13px "Zen Kaku Gothic New",sans-serif;color:#1C1C1C;cursor:pointer}
.v4 .use{margin:16px 16px 0!important;padding:14px!important;border-radius:16px;background:#F4F4F6;border:0!important}
.v4 .use p{margin:0;font-size:13.5px}.v4 .use .seg{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}
.v4 .use .m{font-size:12.5px;color:#4A4A4E;line-height:1.7}.v4 .use .w{font-size:11px;color:#8A8A8E;margin-top:6px}
.v4 .ohb{display:inline-block;margin:10px 16px 0;font-size:13px;font-weight:700;color:#1C1C1C;text-decoration:none;border-bottom:1px solid #1C1C1C}
.v4 .ohv{margin:10px 16px 0;padding:10px 12px;border-radius:12px;background:#F4F4F6;font-size:12.5px;line-height:1.6}
.v4 .ohv.buy{background:#EEF6F1}.v4 .ohv.deal{background:#EEF2F9}
.v4 .ohv i{font-style:normal;font-size:11px;font-weight:700;padding:2px 8px;border-radius:99px;margin-right:6px;background:#fff}
.v4 .ohv.buy i{color:#1F7A4D}.v4 .ohv.deal i{color:#2F5E9E}
html.ok-home .v4 #v4h,html.ok-home .v4 .kat,html.ok-home .v4 #v4m,html.ok-home .v4 #v4my,html.ok-home .v4 .more{display:none!important}
html:not(.ok-home) #okh{display:none}
"""

JS = r"""
/* ===== 11/10 いつもの物（はじめの画面） okai_home.py ===== */
var ICON=__ICON__,ORDER=__ORDER__,SALE=__SALE__,okh=document.getElementById("okh");
function ic(k){return '<svg viewBox="0 0 24 24" aria-hidden="true">'+(ICON[k]||"")+'</svg>';}
function oneUnit(c){var L=c.o.slice(),UT={};L.forEach(function(o){if(o.ut)UT[o.ut]=(UT[o.ut]||0)+1;});var u=Object.keys(UT).sort(function(a,b){return UT[b]-UT[a];})[0];
 if(u)L=L.filter(function(o){return o.ut===u;});return L.sort(function(a,b){return a.u-b.u;});}
function cheap(c){return oneUnit(c)[0];}
function md(d){return (+d.slice(5,7))+"/"+(+d.slice(8,10));}
/* しるし：値下がり中（しらべた日の中で今がいちばん安く、3%以上下がった）・お得（しらべた物の平均より25%以上安い） */
function sig(c){return sigOf(c,cheap(c));}
function sigOf(c,o){if(!o)return null;var r={o:o,cls:"",lab:"",sub:""};
 if(o.h){var ds=Object.keys(o.h).sort();if(ds.length>=4){var vs=ds.map(function(d){return o.h[d];}),now=vs[vs.length-1],mn=Math.min.apply(null,vs),hi=Math.max.apply(null,vs);
  if(now<=mn&&hi>=now*1.03){var i=vs.length-1;while(i>0&&vs[i-1]===now)i--;r.cls="buy";r.lab="値下がり中";r.sub=md(ds[i])+"に"+Math.round((1-now/hi)*100)+"%下がった";return r;}}}
 if(c.avg&&c.unit!=="1L・1kg"&&o.u<=c.avg*0.75){r.cls="deal";r.lab="お得";r.sub="平均より"+Math.round((1-o.u/c.avg)*100)+"%安い";return r;}
 r.sub="平均なみ";return r;}
/* 11/10 種類の画面：答えの箱（しるし・はじめの日の値段・相場）と、1個あたりの値段の動き */
function perH(o){if(!o||!o.h||!o.p)return [];var f=o.u/o.p;return Object.keys(o.h).sort().map(function(d){return [d,o.h[d]*f];});}
function verdict(c,o){var s=sigOf(c,o);if(!s)return "";var u=ohut(c,o),hs=perH(o),t='いちばん安いのは <b>'+yen(o.u)+'</b>円/'+esc(u)+'。';
 if(s.cls)t+=esc(s.sub)+'。';
 if(hs.length>=2&&Math.abs(hs[0][1]-o.u)>=0.05)t+='<br>同じ物が'+md(hs[0][0])+'は'+yen(hs[0][1])+'円でした。';
 if(c.avg&&c.unit!=="1L・1kg")t+=(hs.length>=2&&Math.abs(hs[0][1]-o.u)>=0.05?'':'<br>')+'相場（平均）は'+yen(c.avg)+'円です。';
 var lab=s.lab||(ctxt().length?'この条件で':'いまの値段');
 return '<div class="vd '+s.cls+'"><i>'+esc(lab)+'</i><p>'+t+'</p></div>';}
function bigg(c,o){var hs=perH(o);if(hs.length<2)return "";var W=340,H=112,ps=hs.map(function(x){return x[1];}),lo=Math.min.apply(null,ps),hi=Math.max.apply(null,ps);
 if(hi-lo<hi*0.02){lo=lo*0.97;hi=hi*1.03;}else{var g=(hi-lo)*0.15;lo-=g;hi+=g;}
 var d0=new Date(hs[0][0]),sp=Math.max(1,(new Date(hs[hs.length-1][0])-d0)/864e5),X=function(d){return 16+((new Date(d)-d0)/864e5)/sp*(W-32);},Y=function(v){return 16+(hi-v)/(hi-lo)*(H-44);};
 var pts=hs.map(function(x){return X(x[0]).toFixed(1)+","+Y(x[1]).toFixed(1);}),n=hs.length,st2=Math.max(1,Math.ceil((n-1)/4)),s='';
 s+='<polyline points="'+pts.join(" ")+'"/>';hs.forEach(function(x,i){s+='<circle cx="'+X(x[0]).toFixed(1)+'" cy="'+Y(x[1]).toFixed(1)+'" r="2.4"/>';if(i%st2===0||i===n-1)if(i===n-1||n-1-i>=st2/2)s+='<text x="'+X(x[0]).toFixed(0)+'" y="'+(H-6)+'">'+md(x[0])+'</text>';});
 var f=hs[0],l=hs[n-1];s+='<text class="v" x="'+X(f[0]).toFixed(0)+'" y="'+(Y(f[1])-7).toFixed(0)+'">'+yen(f[1])+'円</text><text class="v e" x="'+X(l[0]).toFixed(0)+'" y="'+(Y(l[1])+(Y(l[1])>H-50?-7:17)).toFixed(0)+'">'+yen(l[1])+'円</text>';
 return '<div class="bgw"><p class="en">PRICE / '+esc(ohut(c,o))+'　いちばん安い物の動き</p><svg class="bg" viewBox="0 0 '+W+' '+H+'" role="img" aria-label="'+esc(o.n.slice(0,30))+'の'+esc(ohut(c,o))+'あたりの値段 '+hs.map(function(x){return md(x[0])+" "+yen(x[1])+"円";}).join("、")+'">'+s+'</svg><p class="gn">送料込み・'+esc(o.w)+'・1日1点</p></div>';}
function ohut(c,o){return (c.unit==="1L・1kg"?(o.ut||"1L"):c.unit).replace("あたり","");}
function today(){var d=new Date(Date.now()+9*36e5);return d.toISOString().slice(0,10);}
function daysLeft(c,k){var m=MY[k];if(!m||!m.b||!c.use)return null;var o=cheap(c);if(!o)return null;var q=c.use[1][1],r=months(c,o,q);if(!r)return null;
 var used=(new Date(today())-new Date(m.b))/864e5;return Math.round(r.m*30.4-used);}
function row(k,mine){var c=C[k],s=sig(c);if(!s)return "";var o=s.o,lf="";
 if(mine){var dl=daysLeft(c,k);lf=dl==null?'<button type="button" class="oh-lf set" data-buy="'+k+'">買った日を入れる</button>':'<button type="button" class="oh-lf'+(dl<=7?" low":"")+'" data-buy="'+k+'">'+(dl<=0?"そろそろなくなる頃":"あと"+dl+"日")+'</button>';}
 return '<article class="oh-it '+s.cls+'"><button type="button" class="oh-ph" data-go="'+k+'" aria-label="'+esc(c.nm)+'をくらべる">'+(o.img?'<img src="'+esc(o.img)+'" alt="" loading="lazy" referrerpolicy="no-referrer">':'')+'<span class="oh-ic">'+ic(k)+'</span></button>'+
  '<div class="oh-b" data-go="'+k+'" role="link" tabindex="0"><span class="oh-t"><b>'+esc(c.nm)+'</b>'+(s.lab?'<i class="oh-sg">'+s.lab+'</i>':'')+lf+'</span>'+
  '<span class="oh-pz"><b>'+yen(o.u)+'</b>円/'+esc(ohut(c,o))+'<small>'+esc(s.sub)+'</small></span><span class="oh-nm">'+esc(o.n)+'　総額'+o.p.toLocaleString()+'円</span></div>'+
  '<a class="oh-go" href="'+esc(o.url)+'" rel="nofollow sponsored noopener" target="_blank" data-k="oh:'+esc(o.n.slice(0,20))+'">'+esc(o.w)+'<br>で見る</a></article>';}
function strip(){var h='<div class="oh-st"><span class="en">'+esc(upd())+'</span><span>楽天・Yahoo!の送料込み '+D.cats.reduce(function(a,c){return a+c.seen;},0).toLocaleString()+'件</span>';
 if(SALE){var now=Date.now(),st0=new Date(SALE.start+":00+09:00"),en=new Date(SALE.end+":00+09:00"),on=now>=st0;
  var dd=Math.ceil(((on?en:st0)-now)/864e5);h+='<a href="/kaimawari">'+esc(SALE.name)+(on?' 開催中<b>あと'+dd+'日</b>':' '+md(SALE.start)+'〜'+(SALE.tbd?'（予定）':'')+'<b>あと'+dd+'日</b>')+'</a>';}
 return h+'</div>';}
var pend={};
function deals(skip,n){return ORDER.filter(function(k){return C[k]&&skip.indexOf(k)<0;}).map(function(k){return [k,sig(C[k])];}).filter(function(x){return x[1]&&x[1].cls;})
 .sort(function(a,b){return (a[1].cls==="buy"?0:1)-(b[1].cls==="buy"?0:1)||a[1].o.u/(C[a[0]].avg||a[1].o.u)-b[1].o.u/(C[b[0]].avg||b[1].o.u);}).slice(0,n).map(function(x){return x[0];});}
function tiles(sel){return '<div class="oh-tls">'+ORDER.filter(function(k){return C[k];}).map(function(k){return '<button type="button" class="oh-tl" data-tl="'+k+'" aria-pressed="'+(!!sel[k])+'">'+ic(k)+'<span>'+esc(C[k].nm)+'</span></button>';}).join("")+'</div>';}
var deferred=null;window.addEventListener("beforeinstallprompt",function(e){e.preventDefault();deferred=e;});
function home(){document.documentElement.classList.add("ok-home");var ks=ORDER.filter(function(k){return MY[k]&&C[k];}),h=strip();
 if(!ks.length){var n=Object.keys(pend).length;
  var dl=deals([],4);
  if(dl.length)h+='<h2 class="oh-h2"><span class="en">TODAY</span>きょうお得な物<small>値下がり中・平均より安い順</small></h2><section class="oh-bd">'+dl.map(function(k){return row(k,false);}).join("")+'</section>';
  h+='<section class="oh-pk"><h2>いつも買う物を、<br>えらんでください</h2><p>えらんだ物だけ、いちばん安い1個あたりと買い時を、毎日2回しらべてお見せします。登録はいりません（この端末だけに残ります）。</p>'+tiles(pend)+
   '<button type="button" class="oh-start" id="ohs"'+(n?'':' disabled')+'>'+(n?n+'つで始める':'えらぶと始められます')+'</button></section>';}
 else{var tot=0,shops={},bl=[];ks.forEach(function(k){var o=cheap(C[k]);if(o){tot+=o.p;shops[o.s]=1;}if(MY[k].b)bl.push(k);});
  h+='<h2 class="oh-h2"><span class="en">MY LIST</span>いつもの物<small>'+ks.length+'つ</small><a href="#ohadd">＋足す・外す</a></h2><section class="oh-bd">'+ks.map(function(k){return row(k,true);}).join("")+'</section>'+
   '<div class="oh-sum"><b>'+ks.length+'つまとめて</b> いちばん安い物で 合計 '+tot.toLocaleString()+'円・'+Object.keys(shops).length+'店<small>送料込みの総額です。お店ごとに届きます。'+(bl.length?'':'「買った日を入れる」を押すと、なくなる日をカレンダーに入れられます。')+'</small>'+
   '<div class="oh-two"><button type="button" id="ohcal"'+(bl.length?'':' disabled')+'>'+'なくなる日をカレンダーに'+'</button><button type="button" id="ohapp">ホーム画面に置く</button></div><p class="oh-help" id="ohhelp" hidden></p></div>';
  var dl=deals(ks,3);if(dl.length)h+='<h2 class="oh-h2"><span class="en">TODAY</span>ほかにもお得な物<small>値下がり中・平均より安い順</small></h2><section class="oh-bd">'+dl.map(function(k){return row(k,false);}).join("")+'</section>';
  h+='<h2 class="oh-h2" id="ohadd"><span class="en">ADD</span>ほかの物を足す<small>タップで足す・外す</small></h2>'+tiles(MY);}
 h+='<p class="oh-note">送料込みの値段 ÷ 量で、1個あたりをくらべています（'+esc(upd())+' 更新・1日2回）。「値下がり中」は11/1からの値段の動き、「お得」は同じ種類でしらべた物（送料込み）の平均とくらべています。なくなる日は、いちばん安い物の量と、1か月に使う量の目安から出しています。</p><input type="date" class="oh-date" id="ohd" aria-label="買った日">';
 okh.innerHTML=h;hbind();}
function hbind(){
 okh.querySelectorAll("[data-go]").forEach(function(b){b.onkeydown=function(e){if(e.key==="Enter")b.click();};b.onclick=function(e){if(e.target.closest("[data-buy]"))return;track("home:"+b.dataset.go);pick(b.dataset.go,true);window.scrollTo(0,0);};});
 okh.querySelectorAll("[data-tl]").forEach(function(b){b.onclick=function(){var k=b.dataset.tl,first=!ORDER.some(function(x){return MY[x]&&C[x];});
  if(first){if(pend[k])delete pend[k];else pend[k]=1;}else{if(MY[k])delete MY[k];else MY[k]={u:cheap(C[k]).u,d:AT};mysave();track("いつもの物:"+k);}
  var y=window.scrollY;home();window.scrollTo(0,y);};});
 var s=document.getElementById("ohs");if(s)s.onclick=function(){Object.keys(pend).forEach(function(k){MY[k]={u:cheap(C[k]).u,d:AT};});pend={};mysave();track("はじめる");home();window.scrollTo(0,0);};
 var di=document.getElementById("ohd"),cur="";
 okh.querySelectorAll("[data-buy]").forEach(function(b){b.onclick=function(e){e.stopPropagation();cur=b.dataset.buy;di.value=MY[cur].b||today();di.max=today();
  try{if(di.showPicker){di.showPicker();return;}}catch(e){}var v=prompt("買った日（例 "+today()+"）",di.value);if(v&&/^\d{4}-\d\d-\d\d$/.test(v)){MY[cur].b=v;mysave();home();}};});
 if(di)di.onchange=function(){if(cur&&MY[cur]&&/^\d{4}-\d\d-\d\d$/.test(di.value)){MY[cur].b=di.value;mysave();track("買った日:"+cur);var y=window.scrollY;home();window.scrollTo(0,y);}};
 var cal=document.getElementById("ohcal");if(cal)cal.onclick=function(){var ev=[];ORDER.forEach(function(k){if(!MY[k]||!C[k])return;var dl=daysLeft(C[k],k);if(dl==null)return;
   var d=new Date(Date.now()+9*36e5+Math.max(1,dl-3)*864e5).toISOString().slice(0,10).replace(/-/g,"");
   ev.push("BEGIN:VEVENT\r\nUID:okaimono-"+k+"-"+d+"@lifenote\r\nDTSTAMP:"+new Date().toISOString().replace(/[-:]/g,"").slice(0,15)+"Z\r\nDTSTART;VALUE=DATE:"+d+"\r\nSUMMARY:"+C[k].nm+"がそろそろなくなります\r\nDESCRIPTION:いちばん安い1個あたりを見る "+location.origin+"/okaimono?k="+k+"\r\nEND:VEVENT");});
  if(!ev.length)return;var t="BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//LIFE NOTE//okaimono//JA\r\n"+ev.join("\r\n")+"\r\nEND:VCALENDAR\r\n";
  var a=document.createElement("a");a.href=URL.createObjectURL(new Blob([t],{type:"text/calendar"}));a.download="okaimono.ics";document.body.appendChild(a);a.click();a.remove();track("カレンダー");};
 var ap=document.getElementById("ohapp"),hp=document.getElementById("ohhelp");if(ap)ap.onclick=function(){track("ホーム画面");
  if(deferred){deferred.prompt();deferred=null;return;}
  hp.hidden=false;hp.innerHTML=/iphone|ipad/i.test(navigator.userAgent)?'iPhone：下の <b>共有ボタン</b>（四角に上向きの矢印）→ <b>ホーム画面に追加</b>。次からアプリのように開けます。':'Android：右上の <b>︙</b> → <b>ホーム画面に追加</b>。次からアプリのように開けます。';};
}
function view(){if(st.k){document.documentElement.classList.remove("ok-home");render();}else home();}
"""


def js(sale):
    return (JS.replace("__ICON__", json.dumps(ICON, ensure_ascii=False))
              .replace("__ORDER__", json.dumps(ORDER))
              .replace("__SALE__", json.dumps(sale, ensure_ascii=False)))


def next_sale(path, now):
    """data/sales.json から、いま開催中か次のセール（終わった物は出さない）。note があるうちは日程が（予定）"""
    try:
        ss = json.load(open(path, encoding="utf-8")).get("sales", [])
    except Exception:
        return None
    t = now.strftime("%Y-%m-%dT%H:%M")
    up = sorted((s for s in ss if s.get("end", "") > t), key=lambda s: s["start"])
    if not up:
        return None
    s = up[0]
    return {"name": s["name"], "start": s["start"], "end": s["end"], "tbd": bool(s.get("note"))}
