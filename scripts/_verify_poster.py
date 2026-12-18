import cv2, numpy as np
p = r"D:\毕业设计\data\扫码海报.png"
img = cv2.imdecode(np.fromfile(p, dtype=np.uint8), cv2.IMREAD_COLOR)
crop = img[1240:1580, 420:780]
big = cv2.resize(crop, None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST)
det = cv2.QRCodeDetector()
for name, im in (("crop", crop), ("big", big)):
    try:
        val, pts, _ = det.detectAndDecode(im)
    except Exception as e:
        val = "ERR " + str(e)
    print(name, "=>", repr(val))
# 兜底：wechat
try:
    w = cv2.wechat_qrcode_WeChatQRCode()
    res, _ = w.detectAndDecode(big)
    print("wechat =>", res)
except Exception as e:
    print("wechat n/a:", e)
