import os
import re

components_dir = r"d:\Graduation_Thesis\client\alothanh\src\components"
pages_dir = r"d:\Graduation_Thesis\client\alothanh\src\pages"

def check_file(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Check for default export
    has_default_export = "export default" in content
    
    # Check for imports
    imports = re.findall(r'import\s+(\w+)\s+from\s+["\'](.+?)["\']', content)
    
    return has_default_export, imports

files_to_check = [
    os.path.join(pages_dir, "App.tsx"),
    os.path.join(components_dir, "MainChat.tsx"),
    os.path.join(components_dir, "Sidebar.tsx"),
    os.path.join(components_dir, "Header.tsx"),
    os.path.join(components_dir, "JobApplicationDashboard.tsx"),
    os.path.join(components_dir, "JobApplicationWorkspace.tsx"),
    os.path.join(components_dir, "thaydoisangtoi.tsx"),
    os.path.join(components_dir, "ChatInput.tsx"),
    os.path.join(components_dir, "RecruitmentPanel.tsx"),
]

for f in files_to_check:
    if os.path.exists(f):
        has_default, imports = check_file(f)
        print(f"File: {os.path.basename(f)}")
        print(f"  Default Export: {has_default}")
        for name, path in imports:
            if path.startswith("."):
                print(f"  Import: {name} from {path}")
    else:
        print(f"File NOT FOUND: {f}")
