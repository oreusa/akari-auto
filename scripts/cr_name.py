"""ウィキメディアの「撮った人」の欄を、ページに出す名前だけにする（1/2 途中で切れた URL や機械の字が約40枚に出ていた）。
関東 scripts/cr_name.py は写し（両方直す）。使い方：from cr_name import nm ; nm(文)"""
import re


def nm(s):
    s = re.sub(r"<[^>]+>", "", s or "").strip()
    s = re.sub(r"^No machine-readable author provided\. ?(.+?)(~commonswiki)? assumed \(based.*$", r"\1", s, flags=re.S)
    s = re.sub(r"^((Original )?uploader was |photo: |Photograph by |Uploader; |User:)", "", s, flags=re.I)
    s = re.sub(r" ?\((talk|Flickr|User:[^)]*)\)", "", s)
    s = re.sub(r"( at ja\.wik.*| from jawp.*| / https?:.*| さん https?:.*| Taken with .*| from [A-Z][\w-]+( City)?,.*| ?\(www\.[^)]*\)?.*)$", "", s, flags=re.S)
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) > 60: s = s[:60].rsplit(" ", 1)[0].rstrip(" ,(（")
    return s
