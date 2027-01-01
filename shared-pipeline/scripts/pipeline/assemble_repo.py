"""Copy a card's deliverables + pipeline files into the repo checkout. usage: assemble_repo.py <repo_dir> <key>... ; 'shared' copies shared-pipeline/"""
import sys, os, shutil, glob, json
R = sys.argv[1]
DIRS = {'opus55': 'opus-5.5', 'haiku55': 'haiku-5.5', 'sonnet55': 'sonnet-5.5', 'fable51-mythos51': 'fable-5.1-mythos-5.1', 'mythos-preview': 'mythos-preview',
        'opus5': 'opus-5', 'sonnet5': 'sonnet-5', 'opus48': 'opus-4.8', 'opus47': 'opus-4.7', 'fable5-mythos5': 'fable-5-mythos-5', 'opus56-sonnet56': 'opus-5.6-sonnet-5.6'}
S = '/mnt/project-files/shared-zh'
def cp(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    (shutil.copytree(src, dst, dirs_exist_ok=True) if os.path.isdir(src) else shutil.copy2(src, dst))
for K in sys.argv[2:]:
    if K == 'shared':
        D = f'{R}/shared-pipeline'; shutil.rmtree(D, ignore_errors=True)
        for f in glob.glob(f'{S}/*.md'): cp(f, f'{D}/prompts/{os.path.basename(f)}')
        for f in ['glossary_all.tsv', 'glossary_base.tsv', 'cards.json', 'cards_zh.json']: cp(f'{S}/{f}', f'{D}/glossary/{f}' if 'glossary' in f else f'{D}/{f}')
        cp(f'{S}/glossary_new', f'{D}/glossary/candidates')
        for f in glob.glob(f'{S}/*.py'): cp(f, f'{D}/scripts/{os.path.basename(f)}')
        for f in glob.glob(f'{S}/pipeline/*.py') + glob.glob(f'{S}/pipeline/*.sh'):
            if not f.endswith('.v1.py'): cp(f, f'{D}/scripts/pipeline/{os.path.basename(f)}')
        for f in glob.glob('/home/user/w/*_wf.js'): cp(f, f'{D}/workflows/{os.path.basename(f)}')
        for f in glob.glob('/home/user/tools/*.py'): cp(f, f'{D}/scripts/images/{os.path.basename(f)}')
        print('shared ok'); continue
    W = f'/mnt/project-files/{K}-zh/work'; O = f'/mnt/project-files/{K}-zh/out'; D = f'{R}/{DIRS[K]}'
    shutil.rmtree(D, ignore_errors=True); os.makedirs(D)
    for f in glob.glob(f'{O}/*.pdf') + glob.glob(f'{O}/*.html'): cp(f, f'{D}/{os.path.basename(f)}')
    cp(f'{O}/翻译说明.md', f'{D}/README.md')
    cp(f'{O}/md', f'{D}/md')
    for f in glob.glob(f'{O}/*翻译资源包.zip'): cp(f, f'{D}/section-2.2/{os.path.basename(f)}')
    P = f'{D}/pipeline'
    for f in ['units.json', 'excluded.json', 'chapter_of.json', 'notes.json', 'notes_extra.json', 'retoc.json']:
        if os.path.exists(f'{W}/{f}'): cp(f'{W}/{f}', f'{P}/data/{f}')
    for d, t in [('trans', 'translations'), ('review', 'review'), ('final', 'final_pass'), ('qa', 'qa'), ('images/spec', 'images/spec'),
                 ('layout.d', 'layout_fixes/layout.d'), ('render_overrides.d', 'layout_fixes/render_overrides.d'), ('redact.d', 'layout_fixes/redact.d')]:
        if os.path.exists(f'{W}/{d}'): cp(f'{W}/{d}', f'{P}/{t}')
    for f in ['render_overrides.json', 'overrides.json', 'layout.json', 'redact.json']:
        if os.path.exists(f'{W}/{f}'): cp(f'{W}/{f}', f'{P}/layout_fixes/{f}')
    print(K, '->', D)
