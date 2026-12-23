"""Exercise the actual Tk project editor/button with only the native file choices supplied by the test."""
import json,os,sys,tkinter as tk,zipfile
from pathlib import Path
from unittest.mock import patch
from PIL import Image,ImageGrab
import project_ui as app,projects

def exercise(out):
    out=Path(out);out.mkdir();folder=out/'Morning';folder.mkdir();icon=out/'blue.png';Image.new('RGB',(73,89),'#185576').save(icon)
    root=tk.Tk();editor=app.Editor(root);root.geometry('760x560+40+40');root.update();output=out/'Morning.roto';project=out/'Morning.1989project'
    with patch.object(app.fd,'askdirectory',return_value=str(folder)):editor.folder()
    with patch.object(app.fd,'askopenfilename',return_value=str(icon)):editor.icon()
    for k,v in dict(appName="Buffer's Speedrun mod",apkName='MyCoolMod.apk',bundleId='app.buffer.n1989.mods.morning',modId='buffer.morning',addWake=True).items():editor.vars[k].set(v)
    with patch.object(app.fd,'asksaveasfilename',return_value=str(project)):editor.save()
    editor.reset()
    with patch.object(app.fd,'askopenfilename',return_value=str(project)):editor.open()
    assert editor.values()==projects.load(project)
    with patch.object(app.fd,'asksaveasfilename',return_value=str(output)),patch.object(app.msg,'showinfo'),patch.object(app.msg,'showerror',side_effect=RuntimeError):editor.build_button.invoke()
    assert output.is_file();root.update();root.lift();root.update();x,y=root.winfo_rootx(),root.winfo_rooty();ImageGrab.grab(bbox=(x,y,x+root.winfo_width(),y+root.winfo_height())).save(out/'compiler.png');root.destroy()
    with zipfile.ZipFile(output) as z:assert json.loads(z.read(projects.EXPORT))['bundleId']=='app.buffer.n1989.mods.morning' and json.loads(z.read(projects.WAKE))=={'speed':10}
if __name__=='__main__':exercise(sys.argv[1])
