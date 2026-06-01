# Control Panel — Final All-in-One

Bu paket Control Panel loyihasining 14 ta phase birlashtirilgan final variantidir.

## Windows demo

`README_WINDOWS.md` faylini o‘qing.

Asosiy tartib:

```cmd
setup_windows.bat
create_admin_windows.bat
seed_demo_windows.bat
run_web_windows.bat
```

## Ubuntu server

`README_UBUNTU.md` faylini o‘qing.

Asosiy tartib:

```bash
sudo ./prepare_postgres_ubuntu.sh control_panel_db control_panel_user 'ControlPanel_2026_Strong!'
sudo ./install_ubuntu.sh /var/www/control-panel
cd /var/www/control-panel
./create_admin_ubuntu.sh
./seed_demo_ubuntu.sh
./start_ubuntu.sh
```

## Muhim

14 ta ZIP alohida qo‘yilmaydi. Bu paketning o‘zi all-in-one.
