# SPDX-License-Identifier: GPL-3.0-or-later
import io, json, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
from flasharchive.storage import staging_directory
from flasharchive import core, releases, runtime

class Response(io.BytesIO):
    def geturl(self):return 'https://release-assets.githubusercontent.com/example'

class Tests(unittest.TestCase):
    def setUp(self):
        self.root = self.enterContext(staging_directory(Path(tempfile.gettempdir())))
    def release(self,tag='v0.2.0',name='FlashArchive-Setup.exe',repo=core.REPO,pre=False):
        return {'tag_name':tag,'draft':False,'prerelease':pre,'assets':[{'name':name,'browser_download_url':f'https://github.com/{repo}/releases/download/{tag}/{name}','digest':'sha256:'+'a'*64,'size':42,'state':'uploaded'}]}
    def test_version(self):self.assertTrue(releases.is_newer('v0.10.0','0.9.0'));self.assertFalse(releases.is_newer('v0.9.0','0.10.0'))
    def test_release_filters(self):
        r=releases.newest([self.release('catalog-9.0.0'),self.release('v2.0.0',pre=True),self.release('v0.3.0'),self.release('v0.12.0')],core.REPO,lambda n:n=='FlashArchive-Setup.exe'); self.assertEqual(r['tag'],'v0.12.0')
    def test_missing_digest(self):
        r=self.release();r['assets'][0]['digest']=None;self.assertIsNone(releases.release_asset(core.REPO,r,lambda n:True))
    def test_url(self):
        for url in ['http://github.com/a','https://github.com.evil.com/a','https://user@github.com/a','https://github.com:8080/a']:
            with self.assertRaises(ValueError):core.checked_url(url)
    def test_redirect(self):
        h=core.Redirects()
        with self.assertRaises(ValueError):h.redirect_request(None,None,302,'',{},'http://github.com/a')
    def test_download(self):
        data=b'hello';target=self.root/'a';expected=__import__('hashlib').sha256(data).hexdigest()
        with patch.object(core,'request',return_value=Response(data)):core.download('https://github.com/a',target,expected,5,10)
        self.assertEqual(target.read_bytes(),data)
        with patch.object(core,'request',return_value=Response(b'other')):
            with self.assertRaises(ValueError):core.download('https://github.com/a',target,expected,5,10)
        self.assertEqual(target.read_bytes(),data);self.assertFalse(list(self.root.glob('*.part')))
    def test_download_oversize(self):
        with patch.object(core,'request',return_value=Response(b'123456')):
            with self.assertRaises(ValueError):core.download('https://github.com/a',self.root/'a','a'*64,5,10)
    def test_zip_traversal(self):
        z=self.root/'bad.zip'
        with zipfile.ZipFile(z,'w') as f:f.writestr('../escape','bad')
        with self.assertRaises(ValueError):runtime.extract_engine(z,self.root/'out')
        self.assertFalse((self.root/'escape').exists())
    def test_zip_good(self):
        z=self.root/'ok.zip'
        with zipfile.ZipFile(z,'w') as f:f.writestr('ruffle.exe','fixture only');f.writestr('LICENSE.md','fixture only')
        self.assertEqual(runtime.extract_engine(z,self.root/'out'),self.root/'out')
    def test_catalog_empty(self):self.assertEqual(core.validate_catalog(core.EMPTY),core.EMPTY)
    def test_catalog_bad(self):
        with self.assertRaises(Exception):core.validate_catalog({'schema_version':3,'catalog_version':'0.1.0','games':[]})
    def test_catalog_entry(self):
        g={'id':'original-test','title':'Fixture','creator':'Test','source_url':'https://example.com','distribution':'github_release','download_url':f'https://github.com/{core.REPO}/releases/download/catalog-0.1.0/test.swf','sha256':'a'*64,'size_bytes':42,'rights':{'status':'authorized','evidence':'fixture only'},'compatibility':{'status':'playable','ruffle_version':'test','platform':'test','notes':''}}
        self.assertEqual(core.validate_catalog({**core.EMPTY,'games':[g]})['games'][0],g)
        with self.assertRaises(ValueError):core.validate_catalog({**core.EMPTY,'games':[g,g]})
        with self.assertRaises(ValueError):core.validate_catalog({**core.EMPTY,'games':[{**g,'download_url':g['download_url'].replace('catalog-0.1.0','latest')}]})
    def test_import(self):
        source=self.root/'Game.swf';source.write_bytes(b'FWS\x08'+(12).to_bytes(4,'little')+b'test')
        with patch.object(core,'DATA',self.root/'data'):
            gid=core.import_game(source);self.assertEqual(core.library()[0]['id'],gid);self.assertEqual(core.game_path(gid).read_bytes(),source.read_bytes())
            with self.assertRaises(ValueError):core.game_path('../bad')
    def test_invalid_swf(self):
        p=self.root/'bad.swf';p.write_bytes(b'not a swf')
        with self.assertRaises(ValueError):core.swf_check(p)
    def test_atomic(self):
        p=self.root/'meta.json';core.atomic_json(p,{'v':1});core.atomic_json(p,{'v':2});self.assertEqual(core.read_json(p,{}),{'v':2})

if __name__=='__main__':unittest.main()
