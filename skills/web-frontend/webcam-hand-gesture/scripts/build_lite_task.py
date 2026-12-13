"""빠른 손 인식 모델(hand_landmarker_lite.task) 만들기.

MediaPipe 공식 hand_landmarker.task는 zip 안에 두 모델이 들어 있다:
  hand_detector.tflite           손바닥 찾기(손을 놓쳤을 때만 돈다)
  hand_landmarks_detector.tflite 관절 21개(손마다 매 프레임 돈다) — 'full' 크기
관절 모델만 MediaPipe의 'lite' 크기(hand_landmark_lite.tflite, 입력·출력·메타데이터 형식이 같다)로 바꿔 다시 묶는다.
가위바위비트에서 잰 값(진짜 MediaPipe 0.10.14, CPU 방식): 손 하나 추적 약 31ms → 15~21ms, 두 손 약 57ms → 29~45ms.
lite 모델은 mediapipe 0.10.18 파이썬 패키지(mediapipe/modules/hand_landmark/)에 들어 있다. 둘 다 Apache 2.0.

사용법: python3 build_lite_task.py [출력=assets/models/hand_landmarker_lite.task]
만든 파일을 페이지와 함께 올리고 hand-tracker.js의 MP.model(기본 'assets/models/hand_landmarker_lite.task')이 그 주소를 가리키게 한다.
Apache 2.0: 다시 배포할 때 라이선스 전문(https://github.com/google-ai-edge/mediapipe/blob/master/LICENSE)과 '관절 모델을 lite로 바꿔 다시 묶음' 변경 고지를 함께 둔다.
"""
import io, os, subprocess, sys, tempfile, urllib.request, zipfile, glob

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join('assets', 'models', 'hand_landmarker_lite.task')
TASK_URL = 'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task'

with tempfile.TemporaryDirectory() as tmp:
    task = urllib.request.urlopen(TASK_URL).read()
    detector = zipfile.ZipFile(io.BytesIO(task)).read('hand_detector.tflite')
    subprocess.run([sys.executable, '-m', 'pip', 'download', 'mediapipe==0.10.18', '--no-deps', '--only-binary=:all:',
                    '--python-version', '3.11', '--platform', 'manylinux_2_17_x86_64', '-d', tmp, '-q'], check=True)
    whl = glob.glob(os.path.join(tmp, 'mediapipe-0.10.18-*.whl'))[0]
    lite = zipfile.ZipFile(whl).read('mediapipe/modules/hand_landmark/hand_landmark_lite.tflite')

os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
# 공식 파일처럼 압축하지 않고(Stored) 묶는다
with zipfile.ZipFile(OUT, 'w', compression=zipfile.ZIP_STORED) as z:
    for name, data in (('hand_detector.tflite', detector), ('hand_landmarks_detector.tflite', lite)):
        info = zipfile.ZipInfo(name, date_time=(2023, 4, 26, 0, 0, 0)); info.external_attr = 0o644 << 16
        z.writestr(info, data)
print(OUT, os.path.getsize(OUT), 'bytes')
