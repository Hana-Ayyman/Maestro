"""Puts Vuforia Engine into the Unity project (unity/README.md, step 3).

Vuforia's download is a .unitypackage that holds the real package (a .tgz) plus an importer
that asks through a dialog. This copies the .tgz straight into MaestroAR/Packages/, where
Packages/manifest.json already points at it, so the project opens with Vuforia in place.
The .tgz is about 140 MB and is not in git (too large for GitHub): everyone does this once.

    python unity/add_vuforia.py C:\\Users\\you\\Downloads\\add-vuforia-package-11-4-4.unitypackage
"""
import sys
import tarfile
from pathlib import Path

PACKAGES = Path(__file__).resolve().parent / "MaestroAR" / "Packages"
WANTED = "com.ptc.vuforia.engine-11.4.4.tgz"      # the name Packages/manifest.json refers to


def main(unitypackage):
    with tarfile.open(unitypackage, "r:gz") as tar:
        for member in tar.getmembers():
            if not member.name.endswith("/pathname"):
                continue
            name = tar.extractfile(member).read().decode("utf-8").splitlines()[0].strip()
            if not name.endswith(".tgz"):
                continue
            if Path(name).name != WANTED:
                sys.exit(f"This download holds {Path(name).name}, but the project expects {WANTED}. "
                         "Download Vuforia Engine 11.4.4, or update Packages/manifest.json and WANTED.")
            asset = tar.extractfile(member.name.rsplit("/", 1)[0] + "/asset")
            PACKAGES.mkdir(parents=True, exist_ok=True)
            (PACKAGES / WANTED).write_bytes(asset.read())
            print(f"wrote {PACKAGES / WANTED}")
            return
    sys.exit("No Vuforia .tgz found in that file. Is it the 'Download for Unity' .unitypackage?")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
