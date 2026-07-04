from pathlib import Path

BASE_URL = "https://www.sczjpx.com"
LOGIN_PAGE = "/home/Login/pcLogin.html"
CAPTCHA_PATH = "/index.php"
CAPTCHA_QUERY = {"m": "Home", "c": "Index", "a": "verify"}
LOGIN_PATH = "/home/Login/login.html"
SESSION_CHECK_PATH = "/home/User/index.html"

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DEFAULT_ACCOUNT_FILE = DATA_DIR / "account.json"
DEFAULT_COOKIES_FILE = DATA_DIR / "cookies.json"
