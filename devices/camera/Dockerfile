# cam1 — a cheap IP camera's HTTP admin panel.
# Protected by HTTP Basic auth with factory-default credentials (admin:admin).
FROM docker.io/library/busybox:1.37

COPY www /www
# httpd.conf lives outside /www so it is not served to clients
COPY httpd.conf /etc/httpd.conf

EXPOSE 80
CMD ["httpd", "-f", "-p", "80", "-h", "/www", "-c", "/etc/httpd.conf"]
