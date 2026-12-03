"""L-code proxy layer: software NAMED in a paper's full text (main body, before the references), from a fixed dictionary of ~130 packages / frameworks /
solvers / simulators. Not a dependency list (no manifest): it is what the paper says it used, so it exists for every paper with a full text, but it is
a noisier, citation-style signal. Same ladder measures are run on it (codedeps.py layers). Writes table `sw(k, pkg)` in repos.sqlite.

  codedeps_sw.py scan      (Slurm; reads the sections sqlite files once)
"""
import glob
import re
import sqlite3
import sys
import time
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

W = Path('/n/fs/resemble/homogenizing-science/studies/homogenization/work')
OUT = W / 'ai40-20261130' / 'labrel' / 'codedeps'
ROUNDS = ['entropy32-20261123', 'entropy32-20261123-d1', 'entropy32-20261123-d2', 'entropy32-20261123-d3', 'entropy32-20261123-d4']
# canonical -> (regex, case-sensitive?)
CI = {
    'torch': r'py\s?torch|torchvision|torchaudio', 'tensorflow': r'tensorflow|tf\.keras', 'keras': r'keras', 'jax': r'\bjax\b|\bflax\b|\boptax\b|\bhaiku\b',
    'numpy': r'numpy', 'scipy': r'scipy', 'pandas': r'pandas', 'scikit-learn': r'scikit[- ]learn|sklearn', 'matplotlib': r'matplotlib|seaborn',
    'transformers': r'hugging\s?face|\btransformers\b library|huggingface', 'vllm': r'\bvllm\b', 'openai-api': r'openai api|gpt-?[345]\S* api|chatgpt api|openai\'s api',
    'langchain': r'langchain|llamaindex|llama-index', 'peft': r'\bpeft\b|\blora\b|\bqlora\b', 'deepspeed': r'deepspeed|megatron|fsdp|accelerate library',
    'lightning': r'pytorch[- ]lightning', 'trl': r'\btrl\b|\bverl\b|openrlhf', 'flash-attention': r'flash[- ]?attention', 'xgboost': r'xgboost|lightgbm|catboost',
    'opencv': r'opencv', 'spacy': r'\bspacy\b|\bnltk\b|\bgensim\b|stanza|corenlp', 'networkx': r'networkx|igraph|graph-tool', 'pyg': r'pytorch geometric|\bdgl\b|deep graph library',
    'onnx': r'\bonnx\b|tensorrt|openvino', 'tvm': r'\btvm\b|\bhalide\b|\bmlir\b|\bllvm\b|\bxla\b|triton', 'cuda': r'\bcuda\b|cudnn|cublas|cutlass', 'opencl': r'opencl|rocm|sycl',
    'mpi': r'\bmpi\b|openmp|\bnccl\b', 'ray': r'ray (?:tune|rllib|serve)|\bdask\b|apache spark|pyspark|hadoop|mapreduce', 'docker': r'docker|kubernetes|singularity',
    'gym': r'openai gym|gymnasium|\bgym\b|stable[- ]baselines|rllib|mujoco|isaac (?:gym|sim|lab)|pybullet|\bdm_control\b|deepmind control', 'ros': r'\bros2?\b(?= )|gazebo|moveit|rviz',
    'carla': r'carla|airsim|habitat|\bai2-?thor\b|robosuite|maniskill|unreal engine', 'blender': r'blender|open3d|pcl library|point cloud library|meshlab|trimesh',
    'gurobi': r'gurobi|cplex|mosek|\bxpress\b|\bscip\b|\bglpk\b|or-tools', 'cvx': r'\bcvx(?:py)?\b|\bcvxopt\b|\byalmip\b|\bsdpt3\b|\bscs\b|\bosqp\b|\becos\b', 'z3': r'\bz3\b|\bcvc[45]\b|yices|\bsmt solver',
    'sat': r'minisat|cadical|kissat|\bsat solver', 'coq': r'\bcoq\b|\blean\s?4?\b|isabelle|\bagda\b|\bdafny\b|why3', 'klee': r'\bklee\b|\bafl\b|libfuzzer|\bangr\b|\bghidra\b|\bidapro\b|valgrind|sanitizer',
    'matlab': r'matlab|simulink', 'mathematica': r'\bmathematica\b|\bwolfram\b|\bsympy\b|\bmaple\b', 'julia': r'\bjulia\b|differentialequations\.jl|flux\.jl', 'rlang': r'\bggplot2?\b|tidyverse|bioconductor|\bcran\b|\blme4\b|\bseurat\b|deseq2|edger|limma',
    'stan': r'\bpymc\d?\b|\bjags\b|\bnumpyro\b|tensorflow probability|\bedward\b|\bpyro\b', 'statsmodels': r'statsmodels|\bspss\b|\bstata\b',
    'qiskit': r'qiskit|cirq|pennylane|pyquil|projectq|\bqutip\b|\btket\b|openqasm', 'gaussian': r'\bgaussian ?\d\d\b|\bvasp\b|quantum espresso|\bgamess\b|psi4|pyscf|\bcp2k\b|\blammps\b|\bgromacs\b|\bnamd\b|openmm|rdkit|openbabel',
    'pytorch3d': r'pytorch3d|nerfstudio|\bnerf\b implementation|kaolin|\bmmcv\b|mmdetection|detectron2|\byolo(?:v\d+)?\b|\btimm\b|openmmlab', 'whisper': r'whisper|wav2vec|espnet|kaldi|torchaudio|librosa|speechbrain|fairseq|nemo toolkit',
    'sbert': r'sentence-?transformers|sbert|faiss|\bscann\b|elasticsearch|lucene|\bpyserini\b|\bbm25\b', 'sqlite': r'postgres(?:ql)?|mysql|sqlite|mongodb|\bredis\b|rocksdb|leveldb|duckdb|clickhouse|cassandra',
    'git': r'github actions|jenkins|travis ci|\bcmake\b|\bbazel\b|\bnpm\b|\bwebpack\b|react\.?js|\bnode\.?js\b|\bwasm\b|webassembly|\brust\b|\bgolang\b', 'verilog': r'verilog|\bvhdl\b|chisel|\bvivado\b|\bquartus\b|\bgem5\b|\bchipyard\b|\bverilator\b|synopsys',
    'ns3': r'\bns-?[23]\b|omnet\+\+|mininet|\bgnu radio\b|\bsionna\b|wireshark|\bdpdk\b|\bebpf\b|\bp4\b(?= )', 'llama': r'\bllama[- ]?\d?\b|mistral|qwen|gemma|\bphi-\d\b|deepseek|falcon-?\d|\bbloom\b|\bt5\b|\bbert\b|\bgpt-?2\b|\broberta\b',
    'gpt4': r'gpt-?4|chatgpt|gpt-?3\.5|claude|gemini|o1-|\bgpt-?5\b', 'wandb': r'weights (?:&|and) biases|wandb|tensorboard|mlflow|\bhydra\b|\boptuna\b|hyperopt', 'jupyter': r'jupyter|colab|\bconda\b|\bpip\b|virtualenv|poetry',
    'selenium': r'selenium|puppeteer|playwright|beautiful ?soup|scrapy|\brequests\b library|\bpraw\b', 'qualtrics': r'qualtrics|mechanical turk|\bmturk\b|prolific academic|prolific\.(?:co|ac)|jspsych|psychopy|lab\.js|otree|\bpavlovia\b',
    'eeg': r'\bmne\b|eeglab|fieldtrip|\bspm\d*\b|\bfsl\b|freesurfer|\bafni\b|nilearn|fmriprep|nibabel|brainstorm', 'bio': r'\bblast\b|bowtie|samtools|\bgatk\b|bwa\b|alphafold|rosetta|\bpymol\b|\bvmd\b|biopython|scanpy|cellranger|\bkallisto\b|hisat',
    'gis': r'\bqgis\b|\barcgis\b|\bgdal\b|geopandas|google earth engine|openstreetmap|\bosmnx\b|\bmodflow\b|\bwrf\b|\bcesm\b|\bgeos-chem\b|\bnetcdf\b|\bxarray\b',
    'finite': r'\bfenics\b|\bdeal\.ii\b|\bpetsc\b|\btrilinos\b|openfoam|\bansys\b|\bcomsol\b|\babaqus\b|\bfiredrake\b|\bsu2\b|\bparaview\b|\bvtk\b|\bhypre\b|\bmfem\b|\bdolfinx?\b',
    'cad': r'solidworks|\bautocad\b|\bcatia\b|\bfusion 360\b|\bopenscad\b|\bcadquery\b|\bkicad\b|\baltium\b|\bltspice\b|\bhspice\b|\bngspice\b|\bpspice\b|\bcst\b|\bhfss\b',
    'unity': r'\bhololens\b|\barkit\b|\bwebxr\b|three\.?js|unity3d|\bd3\.?js\b|\bplotly\b|\bbokeh\b|\bstreamlit\b|\bgradio\b|\bdjango\b|fastapi',
}
CS = {'stan': r'\bStan\b', 'ray': r'\bRay\b', 'sage': r'\bSageMath\b', 'R': r'\bR (?:package|language|software|v?\d)|R Core Team|RStudio', 'c++': r'C\+\+(?:1\d|2\d)?\b', 'java': r'\bJava(?!Script)\b|\bMaven\b|\bGradle\b|\bSpring Boot\b',
      'js': r'JavaScript|TypeScript', 'python': r'\bPython\b'}
BUDGET = 20 * 60
WORKERS = 32
RX = {k: re.compile(v, re.I) for k, v in CI.items()}
RX.update({k: re.compile(v) for k, v in CS.items()})


PATCH = None


def one_file(path):
    con = sqlite3.connect(f'file:{path}?mode=ro', uri=True)
    rows = []
    for k, main in con.execute('select k, main from sections'):
        if not main:
            continue
        try:
            t = zlib.decompress(main).decode('utf8', 'ignore')
        except Exception:
            continue
        for name, rx in RX.items():
            if PATCH is not None and name not in PATCH:
                continue
            if rx.search(t):
                rows.append((k, name))
    con.close()
    return path, rows


def cmd_scan(patch=None):
    """patch: rescan only these dictionary groups (their regexes were corrected): their rows are deleted once, then every file is rescanned for them."""
    global PATCH
    PATCH = set(patch) if patch else None
    db = sqlite3.connect(OUT / 'repos.sqlite')
    db.execute('create table if not exists sw (k text, pkg text)')
    tab = 'sw_done' if patch is None else 'sw_done_patch2'
    db.execute(f'create table if not exists {tab} (path text primary key)')
    if patch and db.execute(f'select count(*) from {tab}').fetchone()[0] == 0:
        db.execute(f'delete from sw where pkg in ({",".join("?" * len(patch))})', list(patch)); db.commit()
    done = {r[0] for r in db.execute(f'select path from {tab}')}
    files = [f for r in ROUNDS for f in sorted(glob.glob(str(W / r / 'sections' / 'sections-*.sqlite'))) if f not in done]
    t0 = time.time()
    with ProcessPoolExecutor(WORKERS) as ex:
        for i in range(0, len(files), WORKERS):
            if time.time() - t0 > BUDGET:
                print('budget reached; rerun to continue', flush=True)
                return
            for path, rows in ex.map(one_file, files[i:i + WORKERS]):
                db.executemany('insert into sw values (?,?)', rows)
                db.execute(f'insert into {tab} values (?)', (path,)); db.commit()
                print(path.split('/')[-3], path.split('/')[-1], len(rows), flush=True)


if __name__ == '__main__':
    cmd_scan(sys.argv[2].split(',') if len(sys.argv) > 2 else None)
