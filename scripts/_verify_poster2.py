import cv2, numpy as np
img = cv2.imdecode(np.fromfile(r"D:\毕业设计\data\扫码海报.png", dtype=np.uint8), cv2.IMREAD_COLOR)
crop = img[1230:1600, 400:800]
print("crop decode =>", repr(cv2.QRCodeDetector().detectAndDecode(crop)[0]))
