import io,json,os,zipfile
from pathlib import Path
from django.conf import settings
from django.core.mail import EmailMessage
from django.core.management import call_command
from django.utils import timezone

def create_backup():
    stamp=timezone.now().strftime('%Y%m%d-%H%M')
    buf=io.BytesIO()
    data=io.StringIO(); call_command('dumpdata',natural_foreign=True,natural_primary=True,exclude=['contenttypes','auth.permission','sessions.session','admin.logentry'],stdout=data)
    safe={k:str(v) for k,v in vars(settings).items() if k.isupper() and not any(s in k for s in ('SECRET','PASSWORD','TOKEN','KEY'))}
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('data.json',data.getvalue())
        z.writestr('settings-safe.json',json.dumps(safe,indent=2,default=str))
        z.writestr('RESTORE.txt','1. Deploy code from GitHub and create .env with your secrets.\n2. Run: python manage.py migrate\n3. Upload this zip to server and run: python manage.py restore_backup backup.zip --yes\nSecrets/passwords are deliberately excluded from email backups.\n')
        media=Path(settings.MEDIA_ROOT)
        if media.exists():
            for f in media.rglob('*'):
                if f.is_file(): z.write(f,'media/'+str(f.relative_to(media)))
    return f'cedarmondtv-backup-{stamp}.zip',buf.getvalue()

def send_backup(recipient):
    name,content=create_backup(); parts=[]; size=20*1024*1024
    chunks=[content[i:i+size] for i in range(0,len(content),size)] or [b'']
    for i,chunk in enumerate(chunks,1):
        suffix=f'.part{i}of{len(chunks)}' if len(chunks)>1 else ''
        msg=EmailMessage(f'Cedarmond TV backup {name}{suffix}','Full backup: all posts, settings (secrets excluded), pictures/media. Restore instructions inside zip.' if len(chunks)==1 else f'Part {i} of {len(chunks)}. Join parts in order to rebuild {name}, then follow RESTORE.txt inside.',settings.DEFAULT_FROM_EMAIL,[recipient])
        msg.attach(name+suffix,chunk,'application/zip'); msg.send(fail_silently=False)
    return name,len(content),len(chunks)


def upload_to_drive(name,content,folder_id=''):
    import urllib.parse,urllib.request,uuid
    cid=os.getenv('GOOGLE_DRIVE_CLIENT_ID'); secret=os.getenv('GOOGLE_DRIVE_CLIENT_SECRET'); refresh=os.getenv('GOOGLE_DRIVE_REFRESH_TOKEN')
    if not (cid and secret and refresh): raise RuntimeError('Google Drive not configured: set GOOGLE_DRIVE_CLIENT_ID, GOOGLE_DRIVE_CLIENT_SECRET, GOOGLE_DRIVE_REFRESH_TOKEN in server .env')
    data=urllib.parse.urlencode({'client_id':cid,'client_secret':secret,'refresh_token':refresh,'grant_type':'refresh_token'}).encode()
    token=json.loads(urllib.request.urlopen('https://oauth2.googleapis.com/token',data=data,timeout=30).read())['access_token']
    boundary='cedarmond-'+uuid.uuid4().hex
    meta={'name':name}; 
    if folder_id: meta['parents']=[folder_id]
    body=(f'--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n'+json.dumps(meta)+f'\r\n--{boundary}\r\nContent-Type: application/zip\r\n\r\n').encode()+content+f'\r\n--{boundary}--'.encode()
    req=urllib.request.Request('https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart&fields=id,name,webViewLink',data=body,headers={'Authorization':'Bearer '+token,'Content-Type':f'multipart/related; boundary={boundary}'},method='POST')
    return json.loads(urllib.request.urlopen(req,timeout=120).read())

def send_backup_everywhere(cfg):
    name,content=create_backup(); size=len(content); chunks=[content[i:i+20*1024*1024] for i in range(0,size,20*1024*1024)] or [b'']
    for i,chunk in enumerate(chunks,1):
        suffix=f'.part{i}of{len(chunks)}' if len(chunks)>1 else ''
        msg=EmailMessage(f'Cedarmond TV backup {name}{suffix}','Full Cedarmond TV backup attached. Restore instructions inside zip.',settings.DEFAULT_FROM_EMAIL,[cfg.recipient_email])
        msg.attach(name+suffix,chunk,'application/zip'); msg.send(fail_silently=False)
    status=f'Sent {name} ({size} bytes, {len(chunks)} email part(s))'
    if cfg.drive_enabled:
        info=upload_to_drive(name,content,cfg.drive_folder_id); status+=f"; Drive file {info.get('id')}"
    return status
