"""Package tracked source and Git history, excluding credentials and runtime data."""
from pathlib import Path
import subprocess,zipfile
root=Path(__file__).resolve().parents[1]
if subprocess.check_output(['git','status','--porcelain'],cwd=root):raise SystemExit('Commit all changes before packaging')
names=[n for n in subprocess.check_output(['git','ls-files','-z'],cwd=root).decode().split('\0') if n]
assert not any(n.startswith(('secrets/','.env','node_modules/')) for n in names)
files=[root/n for n in names]+[p for p in (root/'.git').rglob('*') if p.is_file()]
out=root.parent/'artifacts'/'novaskill-sales-report.zip';out.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
 for p in sorted(files):z.write(p,Path('novaskill-sales-report')/p.relative_to(root))
print(out, out.stat().st_size)
