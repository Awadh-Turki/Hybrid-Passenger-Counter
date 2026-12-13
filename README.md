# Hybrid Passenger Counter System (AI Vision + Embedded RTOS)
# نظام عدّ الركاب الهجين (الرؤية الحاسوبية + الأنظمة المدمجة اللحظية)

A fault-tolerant **Hybrid Passenger Counter System** developed under the *Smart Vehicle* theme (Course EMJ27204, Universiti Malaysia Perlis). The architecture combines a laptop-based **OpenCV** computer vision engine with an independent **Raspberry Pi Pico 2 W** embedded IoT node running a **MicroPython RTOS (`uasyncio`)** and dual **IR Break-Beam sensors**, synchronized in real time via **Blynk Cloud**.

نظام ذكي هجين لعدّ ومراقبة سعة الركاب في وسائل النقل العام تم تطويره ضمن محور *المركبات الذكية* (جامعة ماليزيا برليس - UniMAP). يجمع النظام بين محرك رؤية حاسوبية يعمل بلغة **Python و OpenCV** على الحاسوب، وعقدة تحكم مدمجة مستقلة مبنية على متحكم **Raspberry Pi Pico 2 W** بنظام تشغيل لحظي متعدد المهام (**`uasyncio`**) وحساسات أشعة تحت حمراء مزدوجة (**IR Break-Beam**)، مع مزامنة سحابية لحظية عبر منصة **Blynk Cloud**.

---

## System Architecture & Workflow | معمارية النظام وآلية العمل

1. **Laptop AI Vision Node (`src/laptop_vision.py`):**
   Processes live webcam frames (`640×480`) using **OpenCV** HSV color masking and contour area filtering to detect and count passengers in real time, logging timestamped occupancy records to `data/passenger_log.csv` and syncing counts to Blynk Virtual Pin `V2` with rate limiting (`1.5s`).
   **وحدة الرؤية الحاسوبية (`src/laptop_vision.py`):** تعالج بث الكاميرا المباشر بدقة `640×480` باستخدام مكتبة **OpenCV** وخوارزميات ترشيح الألوان (HSV Masking) والحدود (Contours) لعدّ الركاب لحظياً، وتسجيل البيانات مع الطابع الزمني في ملف `passenger_log.csv` ومزامنتها سحابياً عبر المنفذ الافتراضي `V2`.

2. **Embedded RTOS Edge Node (`src/pico2w_controller.py`):**
   Runs two concurrent non-blocking tasks via MicroPython `uasyncio` on **Raspberry Pi Pico 2 W** so cloud network latency never delays physical safety alarms:
   - **Thread 1 (High-Priority IR State Machine):** Polls entry (`GP20`) and exit (`GP21`) IR break-beam sensors every `10 ms` to determine crossing direction (`IN` vs. `OUT`).
   - **Thread 2 (Reconciliation, Alerts & Cloud Sync):** Fuses IR and AI counts, updates the **16×2 I2C LCD**, drives **Red/Green LEDs** and an **Active Buzzer** (via BC547 NPN transistor) when capacity reaches `MAX_CAPACITY = 5`, and syncs states with **Blynk Cloud** (`V1`, `V2`, `V3`, `V4`).
   **العقدة المدمجة اللحظية (`src/pico2w_controller.py`):** تشغّل مهمتين متزامنتين غير متعطلتين عبر مكتبة `uasyncio` على متحكم **Raspberry Pi Pico 2 W** لضمان استجابة الإنذارات الفورية دون أي تأخير ناتج عن الشبكة.

---

## Priority & Hard Fallback Logic | خوارزمية الأولوية والتصحيح التلقائي

To eliminate false counts from camera occlusions or sensor collisions, the controller continuously evaluates $\Delta = \vert{}\text{IR\_Count} - \text{AI\_Count}\vert{}$:
لتفادي أخطاء العدّ الناتجة عن تداخل الرؤية أو ازدحام العبور، يحسب المتحكم الفارق اللحظي بين قراءة الحساسات والكاميرا وفق القواعد التالية:

| Condition / الشرط | Active Source / المصدر المعتمد | LCD Status / حالة الشاشة | Engineering Rationale / السبب الهندسي |
| :--- | :--- | :--- | :--- |
| $\vert{}\text{IR} - \text{AI}\vert{} \ge 7$ | AI Camera (`ai_count`) | `Cam-Pri` | Overrides severe IR beam interference / تجاوز التداخل الشديد في حساسات الأشعة |
| $2 < \vert{}\text{IR} - \text{AI}\vert{} < 7$ | IR Sensors (`sensor_passengers`) | `IR-Correct` | Hard fallback when vision suffers temporary occlusion / الاعتماد على الحساسات عند حجب الكاميرا |
| $\vert{}\text{IR} - \text{AI}\vert{} \le 2$ | AI Camera (`ai_count`) | `Normal` | Vision and physical sensors agree / تطابق قراءات الرؤية والحساسات |
| $\text{Total} \ge 5$ | Maximum Capacity Reached | `FULL!` | Triggers Red LED + Buzzer alarm immediately / تفعيل الإنذار الضوئي والصوتي فوراً |

---

## Hardware & Pinout | المكونات والتوصيلات الكهربائية

| Component / المكون | Role / الوظيفة | Pico 2 W Pin / المنفذ |
| :--- | :--- | :--- |
| **Raspberry Pi Pico 2 W** | Main Wi-Fi & RTOS Controller / المتحكم الرئيسي | — |
| **IR Break-Beam (Entry)** | Entry Detection Sensor / حساس الدخول | `GP20` (Internal Pull-Up) |
| **IR Break-Beam (Exit)** | Exit Detection Sensor / حساس الخروج | `GP21` (Internal Pull-Up) |
| **I2C LCD (16×2, `0x3E`)** | Live Local Status Display / شاشة العرض المحلية | `SDA → GP4`, `SCL → GP5` |
| **Red LED** | Full Capacity Visual Warning / مؤشر الامتلاء الأحمر | `GP12` |
| **Green LED** | Normal Occupancy Indicator / مؤشر السعة الطبيعية الأخضر | `GP13` |
| **Active Buzzer (BC547 + 1kΩ)** | Audible Overcrowding Alarm / منبه صوتي للازدحام | `GP14` |
| **5V Power Bank** | Portable Power Supply / مصدر طاقة محمول | `VBUS / VSYS` |

---

## Repository Structure | هيكل الملفات

```text
hybrid-passenger-counter/
├── src/
│   ├── laptop_vision.py        # OpenCV HSV passenger detection & Blynk sync | كود الرؤية الحاسوبية على اللابتوب
│   ├── pico2w_controller.py    # Pico 2 W uasyncio RTOS firmware | كود المتحكم المدمج متعدد المهام
│   └── camera_hog_test.py      # Initial HOG pedestrian detector benchmark | تجربة خوارزمية HOG الأولية
├── diagrams/
│   ├── Block_Diagram.png       # High-level system block diagram | المخطط الصندوقي للنظام
│   ├── Schematic_Circuit.jpg   # Hardware wiring schematic | المخطط الكهربائي للتوصيلات
│   ├── Flowchart_Laptop.png    # Laptop AI processing flowchart | المخطط الانسيابي لمسار اللابتوب
│   └── Flowchart_Pico2W.png    # Pico 2 W RTOS firmware flowchart | المخطط الانسيابي لمسار المتحكم
├── docs/
│   ├── Project_Report.pdf      # Complete 17-page technical report | التقرير الهندسي الكامل
│   └── Presentation.pdf        # Project presentation slides | العرض التقديمي للمشروع
├── data/
│   └── passenger_log.csv       # Sample timestamped transit occupancy logs | سجل بيانات الركاب المستخرج
├── requirements.txt            # Python dependencies for laptop node | مكتبات بايثون المطلوبة
└── README.md                   # Bilingual documentation | ملف التوثيق باللغتين
