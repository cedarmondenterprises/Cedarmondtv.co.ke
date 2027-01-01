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
