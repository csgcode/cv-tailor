import os
import shutil
import subprocess

def export_pdf(json_path: str, out_pdf: str, theme: str = "flat") -> bool:
    exe = shutil.which("resume") or shutil.which("npx")
    if not exe:
        return False
    cmd = (
        ["resume", "export", out_pdf, "--resume", json_path, "--theme", theme]
        if os.path.basename(exe) == "resume"
        else ["npx", "resume-cli", "export", out_pdf, "--resume", json_path, "--theme", theme]
    )
    try:
        subprocess.run(cmd, check=True)
        return True
    except Exception:
        return False
