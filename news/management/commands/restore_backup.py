import zipfile,shutil
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.core.management import call_command
class Command(BaseCommand):
    help='Restore a Cedarmond TV backup zip (data + media).'
    def add_arguments(self,p): p.add_argument('zipfile'); p.add_argument('--yes',action='store_true')
    def handle(self,*a,**o):
        if not o['yes']: raise CommandError('Re-run with --yes. This overwrites current data/media.')
        with zipfile.ZipFile(o['zipfile']) as z:
            names=z.namelist()
            if 'data.json' not in names: raise CommandError('Invalid backup: data.json missing')
            tmp=Path('/tmp/cedarmond-restore'); shutil.rmtree(tmp,ignore_errors=True); z.extractall(tmp)
        media=Path(settings.MEDIA_ROOT); media.mkdir(parents=True,exist_ok=True)
        src=tmp/'media'
        if src.exists(): shutil.copytree(src,media,dirs_exist_ok=True)
        call_command('loaddata',str(tmp/'data.json'))
        self.stdout.write(self.style.SUCCESS('Restore complete.'))
