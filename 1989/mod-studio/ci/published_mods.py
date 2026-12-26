"""Open the native catalogue from Home on a clean, shipping-package Android install.
Use the production feed and actual button taps. Never inject files or mock a response.
"""
import re


def check(ui, capture, *, install):
    package='app.buffer.n1989.player'
    assert ui.PKG == package, 'Expected the permanent player, not the catalogue fixture'

    def control(label):
        return ui.wait(lambda n: n.get('package')==package and label in (n.get('text'), n.get('content-desc')), timeout=70)

    ui.tap(ui.control('Add mod', down=False)); ui.tap(control('Published mods'))
    control('Filter by category')
    # A dialog offering URLs can have the right label. Check the foreground component too.
    activities=ui.shell('dumpsys','activity','activities').decode()
    assert re.search(r'(?:topResumedActivity|mResumedActivity)[^\n]*'+re.escape(package) + r'/[^\s}]*ModBrowserActivity\b',activities)
    edit=ui.wait(lambda n: n.get('package')==package and n.get('class')=='android.widget.EditText')
    ui.tap(edit); ui.shell('input','text','Double')
    if b'mInputShown=true' in ui.shell('dumpsys','input_method'):
        ui.shell('input','keyevent','KEYCODE_BACK')
    ui.tap(control('Details: Double Saturation')); control('Back to published mods')
    control('Requires player 26.13 or later')
    capture('published-mod-details.png')
    action=control('Install: Double Saturation'); assert action.get('enabled')=='true'
    if install:
        ui.tap(action); control('Double Saturation: Added to your library.')
        assert control('In library: Double Saturation').get('enabled')=='false'
    ui.tap(control('Back to published mods')); control('Double Saturation'); ui.tap(control('Back'))
    control('1 mod loaded' if install else '0 mods loaded')
