import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from tv_app_catalog import select_apps, STREMIO, TV_PLUS, icon_name, short_name


def app(app_id, **changes):
    package = app_id.split('.')[0]
    row = dict(id=app_id, component='uiapp', disabled='false', nodisplay='false',
               type='wgt', main='true', label=app_id,
               root='/opt/usr/apps/'+package,
               icon='/opt/usr/apps/'+package+'/shared/res/icon.png')
    return {**row, **changes}


class CatalogSelectionTests(unittest.TestCase):
    def required(self):
        return [app(STREMIO), app(TV_PLUS, nodisplay='true')]

    def test_services_hidden_disabled_and_factory_screens_are_excluded(self):
        rows = self.required() + [app('sample.Service', component='svcapp'),
                app('sample.Hidden', nodisplay='true'), app('sample.Off', disabled='true'),
                app('org.tizen.factory', type='tpk'), app('sample.Subapp', main='false')]
        self.assertEqual([STREMIO, TV_PLUS], [r['id'] for r in select_apps(rows)])

    def test_visible_web_apps_and_actual_native_players_are_included(self):
        rows = self.required() + [app('sample.ARTE'),
               app('org.tizen.primevideo', type='tpk', main='false'),
               app('org.tizen.primevideo-dummy', type='tpk')]
        ids = {r['id'] for r in select_apps(rows)}
        self.assertIn('sample.ARTE', ids)
        self.assertIn('org.tizen.primevideo', ids)
        self.assertNotIn('org.tizen.primevideo-dummy', ids)

    def test_store_taglines_are_dropped_from_names(self):
        self.assertEqual(short_name('Spotify - Music and Podcasts'), 'Spotify')
        self.assertEqual(short_name('TF1+ : Streaming, TV en Direct'), 'TF1+')
        self.assertEqual(short_name('Disney+'), 'Disney+')
        self.assertEqual(short_name('ScreenMirroring-app-tv'), 'ScreenMirroring-app-tv')

    def test_icon_path_cannot_escape_own_package(self):
        for path in ['/etc/passwd', '/opt/usr/apps/IkWsFHtOY9/../other/icon.png']:
            with self.assertRaises(ValueError):
                select_apps([app(STREMIO, icon=path), app(TV_PLUS)])

    def test_required_apps_and_unique_ids_are_enforced(self):
        for rows in [[app(STREMIO)], self.required()+[app(STREMIO)]]:
            with self.assertRaises(ValueError): select_apps(rows)
        with self.assertRaises(ValueError): icon_name(app(STREMIO, icon='/tmp/icon.exe'))


if __name__ == '__main__': unittest.main()
