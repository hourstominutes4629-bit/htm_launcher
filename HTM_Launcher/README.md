
# HTM Launcher (Documents 기반 구조)

## 폴더 구조
```
C:\Users\a\Documents\
 ┣ HTM\
 ┣ HTM_Launcher\
 ┃ ┣ launcher\
 ┃ ┃ ┗ launcher.py
 ┃ ┣ requirements.txt
 ┃ ┗ README.md
 ┣ tasks\
 ┃ ┣ sample_task\
 ┃ ┗ sample_task2\
```

- launcher.py 실행 시, `Documents\HTM\tasks` 내 폴더들을 자동으로 탐색합니다.
- 각 폴더 안의 `{폴더명}.py` 또는 `main.py`를 실행합니다.

## 실행
```bash
pip install PyQt5
python C:\Users\a\Documents\HTM\HTM_Launcher\launcher\launcher.py
```
