"""Contrôle du parcours avec un vrai navigateur, captures et serveurs éphémères."""
from pathlib import Path
import os
import subprocess
import sys
import time
import httpx
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
url = "http://127.0.0.1:8765"
dest = root/'docs/captures'
dest.mkdir(exist_ok=True,parents=True)
process = subprocess.Popen([sys.executable,'-m','uvicorn','backend.main:app','--port','8765','--log-level','error'],cwd=root)
try:
    for _ in range(120):
        if process.poll() is not None:
            raise RuntimeError("Impossible de lancer le serveur sur le port 8765.")
        try:
            if httpx.get(url+'/api/health',trust_env=False).status_code==200:
                break
        except httpx.TransportError:
            time.sleep(.25)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or None)
        erreurs = []
        for width, h in [(1360,890),(390,844),(768,1024),(320,780)]:
            page = browser.new_page(viewport={"width":width,"height":h},reduced_motion="reduce")
            page.set_default_timeout(10000)
            page.on("pageerror",lambda e: erreurs.append(str(e)))
            page.goto(url)
            def capture(nom):
                page.wait_for_selector('#'+nom+':visible')
                page.wait_for_timeout(120)
                if width in [1360,390]:
                    page.screenshot(path=dest/(nom+('-mobile' if width==390 else '')+'.png'),full_page=True)
                largeur = page.evaluate('document.documentElement.scrollWidth')
                print(width,nom,largeur,flush=True)
                assert largeur<=width, (nom,largeur)
            capture('accueil')
            page.click('#methode')
            page.click('.fermer')
            page.click('.intro .btn')
            capture('estimation')
            page.click('#calculer')
            capture('resultats')
            print(page.locator('#prix').inner_text(),flush=True)
            page.click('#voirMarche')
            capture('marche')
            assert page.locator('#quartierM').input_value()=='Popincourt'
            page.click('#reset')
            page.select_option('#zoneM','Lyon')
            page.click('#hist button:first-child')
            assert 'annonces' in page.locator('#histTexte').inner_text()
            page.click('nav a[href="#estimation"]')
            page.select_option('#zone','Pays basque')
            page.select_option('#quartier','Biarritz')
            page.click('button[aria-label="Augmenter · Voyageurs"]')
            page.check('#balcon')
            page.click('#calculer')
            page.wait_for_selector('#resultats:visible')
            assert 'Biarritz' in page.locator('#titreBien').inner_text()
            print('Biarritz',page.locator('#prix').inner_text(),flush=True)
            page.close()
        browser.close()
        assert not erreurs, erreurs
finally:
    process.terminate()
    process.wait(timeout=20)
