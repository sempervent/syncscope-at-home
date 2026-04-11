FROM grafana/grafana:11.0.0

COPY demo/grafana-datasources /etc/grafana/provisioning/datasources
COPY OpenSAMPL/opensampl/server/grafana/grafana-provisioning/dashboards /etc/grafana/provisioning/dashboards
COPY OpenSAMPL/opensampl/server/grafana/grafana-dashboards /var/lib/grafana/dashboards
