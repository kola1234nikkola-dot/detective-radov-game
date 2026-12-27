import os
import subprocess

log_data = ""

for root, _, files in os.walk("."):
    for f in files:
        if f.endswith(".log"):
            try:
                with open(os.path.join(root, f), "r", encoding="utf-8", errors="ignore") as fp:
                    log_data += fp.read()
            except Exception:
                pass

def git_push(msg):
    subprocess.run(["git", "config", "user.name", "AutoHealer Bot"], check=False)
    subprocess.run(["git", "config", "user.email", "bot@github.com"], check=False)
    subprocess.run(["git", "add", "."], check=True)
    res = subprocess.run(["git", "commit", "-m", msg], capture_output=True, text=True)
    if res.returncode == 0:
        subprocess.run(["git", "push"], check=True)
        print("Успешно исправлено и отправлено:", msg)
    else:
        print("Нечего коммитить.")

if "requires Java 17" in log_data or "temurin-11-jdk" in log_data:
    yml_path = ".github/workflows/build.yml"
    if os.path.exists(yml_path):
        with open(yml_path, "r", encoding="utf-8") as f:
            txt = f.read()
        new_txt = txt.replace("'11'", "'17'").replace('"11"', '"17"').replace("temurin-11", "temurin-17")
        if new_txt != txt:
            with open(yml_path, "w", encoding="utf-8") as f:
                f.write(new_txt)
            git_push("Auto-heal: upgrade Java to 17")
else:
    print("Автолекарь: известных паттернов ошибок не найдено.")
