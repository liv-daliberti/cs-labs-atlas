"""Read-only revised mechanical replay; preserve every prior candidate receipt."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import atlas_paths as P


def main():
    attempt=os.environ['NTU_STAGE5_ATTEMPT']
    assert re.fullmatch(r'native-\d{2}',attempt)
    assert os.environ.get('NTU_STAGE5_DIAGNOSTIC')
    folder=P.SCRATCH/'ntu-stage5-finish-20261208'/attempt
    seal=json.loads((folder/'input-seal.json').read_text())
    overlay=Path(seal['overlay'])
    env=dict(os.environ,CS_ATLAS_CODE=str(overlay),CS_ATLAS_WORK=str(overlay),CS_ATLAS_HIERARCHY=str(overlay/'hierarchy'),CS_ATLAS_SCHOOLS_TREE=str(overlay/'school-data'),CS_ATLAS_CENSUS=str(overlay/'census'),CS_ATLAS_LISTINGS=str(overlay/'listings'),CS_ATLAS_PERIODS=str(overlay/'periods'),CS_ATLAS_CAPTURES=str(overlay/'captures'),CS_ATLAS_SCHOOL_CONFIGS=str(overlay/'schools'))
    code='import runpy,sys;runpy.run_path(sys.argv[1],run_name="trusted_school_web_bootstrap");runpy.run_path(sys.argv[2],run_name="__main__")'
    subprocess.run([sys.executable,'-I','-u','-c',code,str(Path(os.environ['CS_ATLAS_TOOLS'])/'school_web.py'),str(Path(__file__).with_name('check_new_claims.py'))],env=env,check=True)


if __name__=='__main__':
    main()
