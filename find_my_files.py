import os

print("Searching for your files...")
for root, dirs, files in os.walk("."):
    for file in files:
        if file.endswith(".py"):
            print(f"FOUND: {os.path.join(root, file)}")