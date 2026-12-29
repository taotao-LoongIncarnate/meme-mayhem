PREV=FINAL
PREV_LIST=FINAL_LIST
PREV_MOTION=FINAL_MOTION
FINAL='ede6484fc3301610a9daf5b3d89e01bf9a31ba2faded44d8c11f1cdb40443124'
FINAL_LIST='eb24f4fd2e20862e4f3059e606ec2279ac9a5a9fd0933748863c47de043744c7'
FINAL_ID='e492b2eaa7636f8408fd14fb66f2853ea1e15f23ae552792d01698969b5f3ac9'
FINAL_MOTION='61156fb15b6650b76781ce4dbb3d1a2b9c0b69e08d840388e89dd213f4dad57c'
HAND='ae0dda0c1f98dbd38b50ce0943c6b2ad9e22f6105c6e4b738728ce281eefdec5'
CHANGED={MOTION:FINAL_MOTION,'stage/market.gd':'a34e3ea58bc37c0f1f706805b17053f1375049bece94706e1976c5fb0f63fe3b','visual/fighter_surface.gdshader':'3ff736bc820473b9a2e5afbb28b40f1efe5858b71e06b6356199a683bcfa55fc','visual/sparks.gd':'04032ca4ce1b7757a1bf5c97c330e0f4740a496d0cd58a920bbe4e1a598b195a'}
PRIOR=QA/'evidence/retake03-2b866e6d'
def prior(name):
    need(digest(PRIOR/'evidence.sha256')=='15e982af477c0acc5c7c0b2f8695f730c0ee8de77de13f20e4f201fe61937246','2b seal')
    proof={s[66:]:s[:64] for s in (PRIOR/'evidence.sha256').read_text('utf8').splitlines()}
    need(digest(PRIOR/name)==proof[name],name)
    return PRIOR/name
def verify_delta(folder,parent=None):
    need(digest(folder/'handoff.sha256')==HAND,'receipt')
    stamps={s[66:]:s[:64] for s in (folder/'handoff.sha256').read_text('utf8').splitlines()}
    need(len(stamps)==40 and all(digest(folder/n)==h for n,h in stamps.items()),'40 receipts')
    stamps['handoff.sha256']=HAND
    evidence(folder/'import-evidence')
    need(stamps['source/manifest.json']==stamps['imported/manifest.json']==FINAL and stamps['identity.json']==FINAL_ID and stamps['imported/imported.sha256']==FINAL_LIST,'pins')
    identity=json.loads((folder/'identity.json').read_bytes())
    need(identity['import_origin']==PIN and not identity['editor_reimport'] and identity['changed_paths']==[MOTION],'lineage')
    src=scan(folder/'source/game')
    files=scan(folder/'imported/game')
    need(len(src)==141 and fingerprint(src)==FINAL and CHANGED.items()<=src.items(),'source')
    need(len(files)==193 and listing(files)==(folder/'imported/imported.sha256').read_bytes() and src.items()<=files.items(),'cache')
    for k in ['source','imported']:need(listing(src)==(folder/k/'game.sha256').read_bytes(),'source list')
    gen={k:v for k,v in files.items() if k not in src}
    need(len(gen)==52 and listing(gen)==(folder/'unchanged-generated.sha256').read_bytes(),'derived')
    for pin,compare,keys in [(PIN,LISTING,CHANGED),(PREV,PREV_LIST,CHANGED),(identity['comparison_source'],identity['comparison_imported_listing_sha256'],[MOTION])]:
        base=folder/('parent-'+pin[:8])
        old=json.loads((base/'manifest.json').read_bytes())
        need(fingerprint(old)==pin and digest(base/'imported.sha256')==compare and listing({**old,**gen})==(base/'imported.sha256').read_bytes(),'base')
        need(set(old)==set(src) and {k for k in old if old[k]!=src[k]}==set(keys),'change set')
        if pin==PIN:source_pin(old)
    need(digest(prior('manifest.json'))==PREV,'2b baseline')
    for name in ['boundary.gd','probes.py','ranges.gd','review_ranges.py']:
        need(digest(HERE/name)==digest(prior('tools/'+name)),'prior test '+name)
    check_settings(folder/'imported/game')
    inspect_cache(folder/'imported/game',src,files)
    print('RETAKE04 source=141 imported=193 derived=52 pairs=15 receipts=40 pins OK')
    return src,files,stamps,None
