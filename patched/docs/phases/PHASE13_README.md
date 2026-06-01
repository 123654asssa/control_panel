# Control Panel Phase 13 — Monitoring, Error Center, Service Health Check

Bu patch Phase 1–12 ustiga o‘rnatiladi.

## Qo‘shilganlar

- `/monitoring/` — monitoring markazi
- `/monitoring/errors/` — xatoliklar markazi
- `/monitoring/metrics/` — disk/media/backup/log metric tarixi
- Web exception capture middleware
- HTTP 5xx response capture
- ServiceStatus: web, bot, worker, scheduler, backup timer holati
- HealthCheckRun: database, disk, systemd services tekshiruvi
- SystemMetricSnapshot: disk bo‘sh joy, backup/media/log hajmlari
- `phase13_run_health_check`
- `phase13_monitoring_status`
- `monitoring_health_check.sh`
- systemd timer namunasi: har 15 daqiqada health check

## O‘rnatish

```bash
cd /home/mirolim/upload
unzip control_panel_phase13_monitoring_error_center_patch.zip -d phase13
cd phase13
chmod +x install.sh rollback.sh quick_check.sh
sudo ./install.sh /var/www/control-panel
```

## Tekshirish

```bash
sudo ./quick_check.sh /var/www/control-panel
sudo systemctl restart control-panel-web
sudo systemctl restart control-panel-bot
```

## Web URL

- `/monitoring/`
- `/monitoring/errors/`
- `/monitoring/metrics/`

## Health check timer

```bash
sudo cp deploy/systemd/control-panel-healthcheck.service /etc/systemd/system/
sudo cp deploy/systemd/control-panel-healthcheck.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now control-panel-healthcheck.timer
systemctl list-timers | grep control-panel
```
