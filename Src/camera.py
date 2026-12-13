import cv2

# تفعيل خوارزمية التعرف على الأشخاص (مدمجة في المكتبة ولا تحتاج نت)
hog = cv2.HOGDescriptor()
hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())

# فتح الكاميرا الوهمية (عن طريق برنامج iVCam)
# إذا لم يعمل الرقم 1، جرب تغييره إلى 0 أو 2
cap = cv2.VideoCapture(0)

print("System is running... Press 'q' to stop.")

while True:
    # قراءة الصورة من الكاميرا
    success, frame = cap.read()
    
    if not success:
        print("❌ لم يتم العثور على الكاميرا. تأكد من تشغيل برنامج iVCam في اللابتوب والآيباد.")
        break
        
    # تصغير دقة الكاميرا قليلاً لتسريع المعالجة على اللابتوب
    frame = cv2.resize(frame, (640, 480))
    
    # البحث عن الأشخاص في الصورة الحالية
    boxes, weights = hog.detectMultiScale(frame, winStride=(8, 8))
    
    person_count = 0
    
    # رسم مربع أخضر حول كل شخص يتم التعرف عليه
    for (x, y, w, h) in boxes:
        cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
        person_count += 1
        
    # طباعة عدد الأشخاص على الشاشة
    cv2.putText(frame, f'Persons Count: {person_count}', (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
    
    # عرض النافذة
    cv2.imshow("Smart Camera System", frame)
    
    # إيقاف البرنامج عند الضغط على حرف 'q'
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# إغلاق النوافذ وتحرير الذاكرة
cap.release()
cv2.destroyAllWindows()