from pathlib import Path
r=Path(__file__).resolve().parents[1];p=r/'Tools/prepare_town_ground.py';s=p.read_text(encoding='utf-8');s=s.replace('import sys,json,math,hashlib,time,concurrent.futures as cf,importlib.util','import sys,json,math,hashlib,time,concurrent.futures as cf,importlib.util,threading,os')
s=s.replace("CDEM='https://", "local=threading.local()\nos.environ.setdefault('GDAL_DISABLE_READDIR_ON_OPEN','EMPTY_DIR');os.environ.setdefault('GDAL_HTTP_TIMEOUT','90')\ndef remote_cdem():\n if not hasattr(local,'dem'):local.dem=rasterio.open('/vsicurl/'+CDEM)\n return local.dem\nCDEM='https://")
s=s.replace("with rasterio.open('/vsicurl/'+CDEM) as ds:","if True:\n      ds=remote_cdem()")
s=s.replace('ThreadPoolExecutor(max_workers=2)','ThreadPoolExecutor(max_workers=5)');p.write_text(s,encoding='utf-8')
