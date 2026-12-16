"""Fetch a fixed desktop editor and keep all model files outside the code update."""
import json,os,sys,subprocess,hashlib,zipfile,shutil,threading,time
from pathlib import Path
import requests
from filelock import FileLock
BASE=Path(__file__).resolve().parent
CONFIG=json.loads((BASE/'editor.json').read_text(encoding='utf8'))
ROOT=BASE/('editor-'+CONFIG['revision'][:9])
LOCK=threading.RLock()
proc=None

def run_git(*args):
    return subprocess.check_output(['git','-C',str(ROOT),*args],text=True,env={**os.environ,'GIT_TERMINAL_PROMPT':'0','GIT_LFS_SKIP_SMUDGE':'1'}).strip()

def prepare():
    with LOCK,FileLock(str(BASE/'prepare.lock'),timeout=1):
        if not (ROOT/'.git').exists():
            ROOT.mkdir(exist_ok=True)
            if any(ROOT.iterdir()):raise RuntimeError('The editor folder is not empty. Preserve it and install into a fresh folder.')
            run_git('init')
        rev=CONFIG['revision']
        if not (ROOT/CONFIG['entry']).is_file():
            run_git('fetch','--depth','1','https://github.com/'+CONFIG['repo']+'.git',rev)
            run_git('checkout','--detach',rev)
        if run_git('rev-parse','HEAD')!=rev:raise RuntimeError('Different upstream checkout. Kept unchanged.')
        return 'Editor ready. Choose the models in Settings.'

def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def fetch(url,path,sha256):
    if not url.startswith('https://') or len(sha256)!=64:raise ValueError('Invalid model details')
    if not path.resolve().is_relative_to(ROOT.resolve()):raise ValueError('Choose a local model folder.')
    if path.exists():
        if digest(path)!=sha256:raise ValueError('Existing file differs. It has been left alone. Check '+str(path))
        return
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+'.'+sha256[:12]+'.part')
    n=tmp.stat().st_size if tmp.is_file() else 0
    if not n or digest(tmp)!=sha256:
        with requests.get(url,stream=True,headers={'Range':f'bytes={n}-'} if n else {},timeout=120) as response:
            response.raise_for_status()
            if n and not (response.status_code==206 and response.headers.get('Content-Range','').startswith(f'bytes {n}-')):
                raise RuntimeError('The host did not resume the partial download. Original kept.')
            with tmp.open('ab' if n else 'xb') as f:
                for block in response.iter_content(4194304):f.write(block)
    if digest(tmp)!=sha256:raise ValueError('Checksum mismatch for '+str(tmp))
    tmp.rename(path)

def unpack(archive,dest):
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            if info.is_dir():continue
            name=Path(info.filename).name
            if name.lower().endswith(('.onnx','.pth','.exe','.dll')) and ':' not in name:
                p=dest/name
                if not p.resolve().is_relative_to(ROOT.resolve()):raise ValueError('Unexpected output path')
                dest.mkdir(parents=True,exist_ok=True)
                with z.open(info) as src:
                    if p.exists():
                        if digest(p)!=hashlib.file_digest(src,'sha256').hexdigest():
                            raise ValueError('Existing file differs. Kept unchanged at '+str(p))
                        continue
                    part=p.with_suffix(p.suffix+f'.{time.time_ns()}.part')
                    with part.open('xb') as dst:shutil.copyfileobj(src,dst,4194304)
                    part.rename(p)

def busy():
    return proc is not None and proc.poll() is None

def install(choice):
    prepare()
    with LOCK,FileLock(str(BASE/'prepare.lock'),timeout=1):
        if busy():raise RuntimeError('Close the desktop editor before changing models.')
        for item in CONFIG['files']:
            if item.get('group') and choice!='All' and item['group']!=choice:continue
            target=ROOT/item['path']
            print('Checking',target.name,flush=True)
            fetch(item['url'],target,item['sha256'])
            if item.get('extract'):unpack(target,ROOT/item['extract'])
        return 'Downloads verified. Return to Studio to open the editor.'

def launch():
    global proc
    prepare()
    with LOCK,FileLock(str(BASE/'prepare.lock'),timeout=1):
        if busy():return 'The editor is already open.'
        env={**os.environ,'PYTHONPATH':str(ROOT),'PYTHONNOUSERSITE':'1','PYTHONUTF8':'1','PATH':str(ROOT/'dependencies/bin')+os.pathsep+os.environ['PATH']}
        entry=ROOT/CONFIG['entry']
        if (BASE/'native_core.py').exists():entry=BASE/'native_core.py'
        proc=subprocess.Popen([sys.executable,str(entry)],cwd=ROOT,env=env)
        return 'Opening the editor. Check the command window if startup fails.'

if __name__=='__main__':
    import argparse,branding,gradio as gr
    ap=argparse.ArgumentParser()
    ap.add_argument('--port',type=int)
    ap.add_argument('--no-browser',action='store_true')
    args=ap.parse_args()
    with gr.Blocks(title=CONFIG['title']+' | Get Going Fast') as ui:
        gr.HTML(branding.banner(CONFIG['title'],CONFIG['summary']))
        with gr.Tab('Studio'):
            gr.Markdown('Open **Settings** first to prepare models. Use images or video you have permission to edit. Keep this window open while you use the desktop editor.')
            msg=gr.Markdown()
            gr.Button('Open '+CONFIG['title'],variant='primary').click(launch,outputs=msg)
        with gr.Tab('Settings'):
            gr.Markdown(CONFIG['help'])
            choice=gr.Radio(CONFIG['groups'],value=CONFIG['groups'][0],label='Models')
            status=gr.Markdown()
            gr.Button('Prepare editor only').click(prepare,outputs=status)
            gr.Button('Download and verify models',variant='primary').click(install,choice,status)
    ui.launch(server_name='127.0.0.1',server_port=args.port,inbrowser=not args.no_browser,css=branding.CSS,show_error=True)
