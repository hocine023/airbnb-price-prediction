"""Lancement de Nuitée ou exécution isolée des notebooks avec le Python actif."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def executer(chemin):
    """Chaque notebook s’exécute dans un processus neuf, avec capture des sorties riches."""
    import base64
    import nbformat
    os.environ['MPLBACKEND'] = 'module://matplotlib_inline.backend_inline'
    from IPython.core.interactiveshell import InteractiveShell
    from IPython.utils.capture import capture_output
    from matplotlib_inline.backend_inline import set_matplotlib_formats

    shell = InteractiveShell.instance()
    set_matplotlib_formats('png')
    doc = nbformat.read(chemin, as_version=4)
    code = [cell for cell in doc.cells if cell.cell_type=='code']
    for i,cell in enumerate(code,1):
        print(f'{chemin.name} · cellule {i}/{len(code)}', flush=True)
        # Le moteur en ligne est déjà activé, cette directive sert dans VS Code.
        source = cell.source.removeprefix('%matplotlib inline')
        with capture_output() as sortie:
            execution = shell.run_cell(source,store_history=True)
        if not execution.success:
            print(sortie.stdout,sortie.stderr)
            execution.raise_error()
        cell.execution_count = i
        cell.outputs = []
        for flux,contenu in [('stdout',sortie.stdout),('stderr',sortie.stderr)]:
            if contenu:
                cell.outputs.append(nbformat.v4.new_output('stream',name=flux,text=contenu))
        for resultat in sortie.outputs:
            donnees = {k:base64.b64encode(v).decode() if isinstance(v,bytes) else v
                       for k,v in resultat.data.items()}
            cell.outputs.append(nbformat.v4.new_output('display_data',data=donnees,metadata=resultat.metadata))
    nbformat.validate(doc)
    tmp = chemin.with_suffix('.tmp')
    nbformat.write(doc,tmp)
    tmp.replace(chemin)


if __name__ == '__main__':
    os.chdir(ROOT)
    parser = argparse.ArgumentParser()
    parser.add_argument('action',choices=['web','build','01','02','03'],nargs='?',default='web')
    parser.add_argument('--raw',type=Path)
    opt = parser.parse_args()
    if opt.raw:
        os.environ['RAW_DIR'] = str(opt.raw.resolve())
    if opt.action=='web':
        import uvicorn
        uvicorn.run('backend.main:app',host='127.0.0.1',port=8000)
    elif opt.action=='build':
        for numero in ['01','02','03']:
            subprocess.run([sys.executable,__file__,numero],check=True)
    else:
        for lib in ['OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS']:
            os.environ[lib] = '1'
        chemin, = (ROOT/'notebooks').glob(opt.action+'*.ipynb')
        executer(chemin)
