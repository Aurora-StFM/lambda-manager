# SPDX-License-Identifier: GPL-3.0-or-later

app_id = 'io.github.aurora_stfm.LambdaManager.Gtk'
python = import('python').find_installation(get_option('python'), modules: ['gi'])

prefix = get_option('prefix')
pkgdatadir = prefix / get_option('datadir') / 'lambda-manager-gtk'
libexecdir = prefix / get_option('libexecdir') / 'lambda-manager-gtk'
localedir = prefix / get_option('localedir')

conf = configuration_data()
conf.set('PYTHON', python.full_path())
conf.set('VERSION', meson.project_version())
conf.set('PKGDATADIR', pkgdatadir)
conf.set('LIBEXECDIR', libexecdir)
conf.set('LOCALEDIR', localedir)
conf.set('APP_ID', app_id)

# --- the app -----------------------------------------------------------------
install_subdir('lambda_manager', install_dir: pkgdatadir,
  exclude_files: ['_paths.py'], exclude_directories: ['__pycache__', 'pages/__pycache__'])
configure_file(input: 'paths.py.in', output: '_paths.py', configuration: conf,
  install_dir: pkgdatadir / 'lambda_manager')
configure_file(input: 'lambda-manager-gtk.in', output: 'lambda-manager-gtk', configuration: conf,
  install_dir: get_option('bindir'), install_mode: 'rwxr-xr-x')
# The traced pictures of the device, cover and pen, shared with the Qt version.
install_data(files('../src/images/device.svg', '../src/images/cover.svg', '../src/images/pen.svg'),
  install_dir: pkgdatadir / 'images')

configure_file(input: 'data/app.desktop.in', output: app_id + '.desktop', configuration: conf,
  install_dir: get_option('datadir') / 'applications')
configure_file(input: 'data/app.metainfo.xml.in', output: app_id + '.metainfo.xml', configuration: conf,
  install_dir: get_option('datadir') / 'metainfo')
install_data('../data/icons/io.github.aurora_stfm.LambdaManager.svg',
  install_dir: get_option('datadir') / 'icons' / 'hicolor' / 'scalable' / 'apps',
  rename: app_id + '.svg')

# --- the root helper (pkexec) ------------------------------------------------
# Two entry points with their own polkit actions; see helper/helper.py.
install_data('helper/helper.py', install_dir: libexecdir, install_mode: 'rwxr-xr-x')
foreach group : ['admin', 'user']
  helper_conf = configuration_data()
  helper_conf.merge_from(conf)
  helper_conf.set('GROUP', group)
  configure_file(input: 'helper/entry.in', output: group + '-helper', configuration: helper_conf,
    install_dir: libexecdir, install_mode: 'rwxr-xr-x')
endforeach
configure_file(input: 'data/helper.policy.in', output: 'io.github.aurorastfm.lambdamanager.gtk.policy',
  configuration: conf, install_dir: get_option('datadir') / 'polkit-1' / 'actions')

# --- the pen's top button (runs in the background, per user) ----------------
configure_file(input: 'pen/pen-buttons.py', output: 'lambda-manager-gtk-pen', configuration: conf,
  install_dir: libexecdir, install_mode: 'rwxr-xr-x')
configure_file(input: 'data/pen.desktop.in', output: app_id + '.Pen.desktop', configuration: conf,
  install_dir: get_option('sysconfdir') / 'xdg' / 'autostart')
install_data('../data/70-lambda-manager-pen.rules',
  install_dir: get_option('prefix') / 'lib' / 'udev' / 'rules.d',
  rename: '70-lambda-manager-gtk-pen.rules')
