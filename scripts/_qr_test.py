import cv2, numpy as np, qrcode
URL = "https://oral-app-jrkuouxswappmlgbwa26fzb.streamlit.app"
qr = qrcode.QRCode(border=1, box_size=10, error_correction=qrcode.constants.ERROR_CORRECT_H)
qr.add_data(URL)
qr.make(fit=True)
qimg = qr.make_image(fill_color="#0F4D59", back_color="white").convert("RGB")
qimg.save(r"D:\毕业设计\data\_qr_only.png")
a = cv2.imdecode(np.fromfile(r"D:\毕业设计\data\_qr_only.png", dtype=np.uint8), cv2.IMREAD_COLOR)
print("qr size", a.shape)
print("decode plain =>", repr(cv2.QRCodeDetector().detectAndDecode(a)[0]))
b = cv2.resize(a, (300,300), interpolation=cv2.INTER_LANCZOS4)
print("decode resized =>", repr(cv2.QRCodeDetector().detectAndDecode(b)[0]))
