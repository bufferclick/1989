"""Independent expectations for checks of the development player's always-on quiet boot.
No APK is modified here. Compare all PlayerSettings, not just the graphics fields, and
never use the settings found in the installed candidate as its own expected baseline.
"""
import copy
import struct


def quiet_player(stock):
    assert stock['m_ShowUnitySplashScreen'] and stock['m_ShowUnitySplashLogo']
    logos = stock['m_SplashScreenLogos']
    assert [row['logo'] for row in logos] == [{'m_FileID': 1, 'm_PathID': n} for n in (1726, 1727, 1728)]
    assert logos[0]['duration'] == 2.
    result = copy.deepcopy(stock)
    first = result['m_SplashScreenLogos'][0]
    first['duration'], = struct.unpack('<f', struct.pack('<f', 2. / 50))
    result['m_SplashScreenLogos'] = [first]
    return result


def quiet_bank(body):
    from recipe import read
    sf = read(body)
    player, = [o for o in sf.objects.values() if o.type.name == 'PlayerSettings']
    old = player.get_raw_data()
    tree = player.read_typetree()
    assert player.save_typetree(tree) == old
    new = player.save_typetree(quiet_player(tree))
    assert len(old) - len(new) == 32
    # The signed layout retains the following objects' original addresses. Expect the
    # independently serialized shorter object, its size entry, and precisely 32 zeros.
    descriptor = struct.pack('<qqIi', player.path_id, player.byte_start - sf.header.data_offset, len(old), player.type_id)
    metadata = body[:sf.header.data_offset]
    assert sf.header.version == 22 and metadata.count(descriptor) == 1
    expected = bytearray(body)
    struct.pack_into('<I', expected, metadata.index(descriptor) + 16, len(new))
    expected[player.byte_start:player.byte_start + len(old)] = new + bytes(len(old) - len(new))
    return bytes(expected)
