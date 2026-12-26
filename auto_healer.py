import glob
import os
import subprocess

# Считаем, сколько авто-исправлений уже было сделано подряд (защита от вечного цикла)
log_out = subprocess.check_output(["git", "log", "-n", "6", "--pretty=%s"]).decode("utf-8", errors="replace")
heal_count = sum(1 for line in log_out.splitlines() if line.startswith("Auto-heal"))
if heal_count >= 4:
    print("Достигнут лимит из 4 авто-исправлений подряд. Останавливаюсь.")
    exit(0)

# Собираем все логи buildozer в проекте
full_log = ""
for path in glob.glob("**/*.log", recursive=True) + ["buildozer_output.txt"]:
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            full_log += f.read() + "\n"

with open("buildozer.spec", "r", encoding="utf-8") as f:
    spec = f.read()
with open(".github/workflows/build.yml", "r", encoding="utf-8") as f:
    yml = f.read()

fixed = False
msg = ""

# 1. Ошибка поиска clang в libthorvg при старом NDK
if "libthorvg" in full_log and "IndexError" in full_log and "android.ndk =" in spec:
    spec = "\n".join([l for l in spec.splitlines() if not l.strip().startswith("android.ndk =")]) + "\n"
    msg = "Auto-heal 1: use default NDK for libthorvg"
    fixed = True

# 2. Нестабильная ветка develop -> откат на стабильный релиз p4a + NDK 25b
elif ("libthorvg" in full_log or "Error compiling Cython" in full_log) and "p4a.branch = develop" in spec:
    spec = spec.replace("p4a.branch = develop", "p4a.branch = release-2024.01.21")
    if "android.ndk =" not in spec:
        spec = spec.replace("android.api = 33", "android.api = 33\nandroid.ndk = 25b")
    msg = "Auto-heal 2: switch to stable p4a release-2024.01.21"
    fixed = True

# 3. Баг pip capture_logging на Python 3.14 -> ставим Python 3.10
elif "capture_logging" in full_log and "3.11" in yml:
    yml = yml.replace("python-version: '3.11'", "python-version: '3.10'")
    msg = "Auto-heal 3: switch Python runner to 3.10"
    fixed = True

# 4. Конфликт версий Java 17 и Gradle -> переключаем на Java 11
elif ("Gradle" in full_log or "Unsupported class file major version" in full_log) and "openjdk-17-jdk" in yml:
    yml = yml.replace("openjdk-17-jdk", "openjdk-11-jdk")
    msg = "Auto-heal 4: switch JDK 17 to JDK 11"
    fixed = True

# 5. Не найден пакет build-tools -> фиксируем 34.0.0
elif "Failed to find package build-tools" in full_log and "android.build_tools" not in spec:
    spec = spec.replace("android.api = 33", "android.api = 33\nandroid.build_tools = 34.0.0")
    msg = "Auto-heal 5: pin build_tools 34.0.0"
    fixed = True

if not fixed:
    print("Новая неизвестная ошибка — автолекарь не нашёл готового рецепта.")
    exit(0)

with open("buildozer.spec", "w", encoding="utf-8") as f:
    f.write(spec)
with open(".github/workflows/build.yml", "w", encoding="utf-8") as f:
    f.write(yml)

subprocess.run(["git", "config", "user.name", "Auto-Healer Bot"], check=True)
subprocess.run(["git", "config", "user.email", "bot@https://github.com"], check=True)
subprocess.run(["git", "add", "buildozer.spec", ".github/workflows/build.yml"], check=True)
subprocess.run(["git", "commit", "-m", msg], check=True)
subprocess.run(["git", "push"], check=True)
print("Успешно исправлено и отправлено:", msg)
