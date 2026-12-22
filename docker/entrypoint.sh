#!/bin/bash
set -e

: "${CTF_SECRET:?CTF_SECRET must be set}"
export CTF_SECRET

flag() { python3 /opt/generate_flags.py "$1"; }

SVC_USER="svc_points"
SVC_PASSWORD="Replay-Signed-6!"

echo "[*] Starting Anvil (local devnet)..."
/root/.foundry/bin/anvil --host 0.0.0.0 --port 8545 > /opt/anvil.log 2>&1 &

echo "[*] Starting flagd (deploys PointsBank + serves flags)..."
/opt/venv/bin/python3 /opt/flagd.py > /opt/flagd.log 2>&1 &

if ! id "$SVC_USER" &>/dev/null; then
    useradd -m -s /bin/bash "$SVC_USER"
fi
echo "${SVC_USER}:${SVC_PASSWORD}" | chpasswd

mkdir -p /run/sshd

HOME_DIR="/home/${SVC_USER}"
echo "$(flag 6)" > "$HOME_DIR/user.txt"

cat << EOF > "$HOME_DIR/notes.txt"
To-do:
- Stop reusing the PointsBank deploy account's password for this shell
  account's own login.
- Ops gave me passwordless sudo on 'awk' ages ago so I could reformat
  log exports without bugging IT for root. Never got around to asking
  for anything narrower.

Flag 7: $(flag 7)
EOF
chown -R "$SVC_USER:$SVC_USER" "$HOME_DIR"
chmod 600 "$HOME_DIR/user.txt"
chmod 644 "$HOME_DIR/notes.txt"

mkdir -p /var/log
cat << EOF > /var/log/ledgerfall_ops.log
[ops] PointsBank flagged for the independent audit after the missing
      replay protection on metaTransfer was spotted in a routine code read
[ops] ${SVC_USER} password unchanged since provisioning

Flag 8: $(flag 8)
EOF
chown root:root /var/log/ledgerfall_ops.log
chmod 600 /var/log/ledgerfall_ops.log

cat << EOF > /etc/sudoers.d/${SVC_USER}
${SVC_USER} ALL=(ALL) NOPASSWD: /usr/bin/awk
EOF
chmod 440 /etc/sudoers.d/${SVC_USER}

mkdir -p /root
cat << EOF > /root/audit_notes.txt
This contract was flagged for the independent audit the moment Wren's
engagement started. Nobody got to it before you did.

Flag 9: $(flag 9)
EOF
chmod 600 /root/audit_notes.txt

echo "$(flag 10)" > /root/root.txt
chmod 600 /root/root.txt

ssh-keygen -A

cat << 'EOF' > /etc/ssh/sshd_config.d/90-svc-points-password-auth.conf
Match User svc_points
    PasswordAuthentication yes
EOF
chmod 644 /etc/ssh/sshd_config.d/90-svc-points-password-auth.conf
sshd -t

service ssh start

wait -n
