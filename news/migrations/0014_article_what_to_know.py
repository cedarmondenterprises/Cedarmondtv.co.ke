from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies=[('news','0013_electiondeadline')]
    operations=[migrations.AddField(model_name='article',name='what_to_know',field=models.TextField(blank=True,help_text='Optional: three editor-approved bullets, one per line. Leave empty to hide.')),migrations.AddField(model_name='historicalarticle',name='what_to_know',field=models.TextField(blank=True,help_text='Optional: three editor-approved bullets, one per line. Leave empty to hide.'))]
