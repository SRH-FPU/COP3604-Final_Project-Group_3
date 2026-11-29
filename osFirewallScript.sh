#!/bin/bash
if ! /usr/sbin/ufw status | /usr/bin/grep -q "Status: active"; then
  ufw default deny incoming
  ufw default allow outgoing
  ufw allow 80/tcp
  ufw allow 443/tcp
  ufw allow from 35.235.240.0/20 to any port 22 proto tcp
  ufw allow from 10.10.0.0/24 to any port 22 proto tcp
  ufw --force enable
  ufw status verbose
fi
