
# 1. 確認當前目錄（應該在專案根目錄）
# 2. 建立虛擬環境（建議）
python -m venv venv

# 3. 啟動虛擬環境
# Windows
venv\Scripts\activate
# 或者
.\venv\Scripts\activate.bat

# 4. 升級 pip（建議）
python -m pip install --upgrade pip

# 5. 安裝 requirements.txt
pip install -r requirements.txt