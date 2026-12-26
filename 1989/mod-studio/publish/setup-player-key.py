"""Run only on your own computer. Create a private backup and set the player-only Actions secret via stdin."""
import argparse,base64,getpass,json,os,shutil,subprocess,sys
from pathlib import Path


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('backup',type=Path,help='New .p12 file OUTSIDE the checkout; back it up privately')
    parser.add_argument('--existing',action='store_true',help='Use your existing PKCS12 backup, alias player');args=parser.parse_args()
    if not sys.stdin.isatty() or not all(shutil.which(t) for t in ('gh','keytool')):sys.exit('Use a private interactive terminal with GitHub CLI and JDK 17 installed.')
    path=args.backup.expanduser().resolve();root=Path(__file__).resolve().parents[3]
    if path==root or root in path.parents or not path.parent.is_dir() or args.backup.expanduser().is_symlink() or path.exists()!=args.existing:sys.exit('Choose an existing private folder outside this repo. Never overwrite a key.')
    repo='bufferclick/1989';secret='ANDROID_PLAYER_SIGNING'
    names=subprocess.check_output(['gh','api',f'repos/{repo}/actions/secrets?per_page=100','--paginate','--jq','.secrets[].name'],text=True)
    if secret in [line.split()[0] for line in names.splitlines() if line.strip()]:sys.exit('Player signing is already configured. Not replacing it.')
    pwd=getpass.getpass('Backup password (12+ characters; store securely): ')
    if len(pwd)<12:sys.exit('Use at least 12 characters.')
    env={**os.environ,'PLAYER_BACKUP_PASSWORD':pwd};os.umask(0o077)
    if not args.existing:
        if getpass.getpass('Confirm password: ')!=pwd:sys.exit('Passwords do not match.')
        subprocess.run(['keytool','-genkeypair','-noprompt','-keystore',str(path),'-storetype','PKCS12','-storepass:env','PLAYER_BACKUP_PASSWORD','-alias','player','-keyalg','RSA','-keysize','3072','-validity','10000','-dname','CN=1989 Player by Buffer'],env=env,check=True)
    listing=subprocess.check_output(['keytool','-J-Duser.language=en','-list','-v','-keystore',str(path),'-storepass:env','PLAYER_BACKUP_PASSWORD','-alias','player'],env=env,text=True)
    if 'PrivateKeyEntry' not in listing or not 0<path.stat().st_size<32768:sys.exit('Expected a small PKCS12 private key with alias player.')
    encoded=json.dumps(dict(store=base64.b64encode(path.read_bytes()).decode(),alias='player',password=pwd)).encode()
    subprocess.run(['gh','secret','set',secret,'--repo',repo],input=encoded,check=True);print('Configured. Keep your encrypted backup and password privately. You can now build the stable player.')

if __name__=='__main__':main()
