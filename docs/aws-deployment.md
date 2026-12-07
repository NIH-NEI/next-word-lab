# Host The Next Word Lab on AWS EC2

Participants use a shared browser URL while the EC2 instance performs the model calculations. This guide follows our original setup: prepare the application source and model files on EC2, build a Docker image there, then run it behind Nginx with a workshop login. The GitHub checkout replaces the source-archive uploads used during our initial setup.

The access path is:

**Participant browser → Nginx on port 80 → shared workshop login → Docker on private port 8765 → application on container port 8080.**

This is the shared instructor workspace used in the workshop. Saved fine-tunes and deletion controls are shared, and larger-model requests run one at a time. Only the tiny model is fine-tuned through the app; the larger model and uveitis adapter are prepared comparisons. This guide does not add isolated participant sessions.

## 1. Prepare the instance

In the AWS EC2 console, launch an **Ubuntu Server 24.04 LTS, x86_64/AMD64** instance with an EBS-backed root disk. The image uses CPU PyTorch; a GPU is not required.

The workshop setup used an **m7i.4xlarge (16 vCPU, 64 GiB RAM), with 60 GiB gp3 storage**. A smaller **m7i.xlarge (4 vCPU, 16 GiB RAM)** was used during setup. These are reference configurations, not a guarantee of a particular class size or response time; larger-model requests can queue even on a larger instance.

Select an SSH key pair and keep its private key on your own computer. Associate an **Elastic IP** if you want a stable workshop address. Configure the instance's security group:

| Inbound port | Source | Purpose |
| --- | --- | --- |
| TCP 22 | Your current administration public IP, usually `/32` | SSH administration |
| TCP 80 | Your workshop network or intended participant public-IP ranges | Password-protected browser access |
| TCP 8765 and 8080 | No public inbound rules | Private application connection only |

The instance needs outbound access for Ubuntu packages, Docker Hub and the first Hugging Face model download. If a host firewall is enabled, allow SSH and HTTP there as well before changing access. AWS describes the corresponding [security-group rules](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/security-group-rules-reference.html).

The following setup uses HTTP for a restricted pilot, as in the workshop. Basic Authentication over HTTP does **not** encrypt the password or submitted text. Use a temporary workshop password and public/non-sensitive examples; use HTTPS for broader deployment.

## 2. Log in from your computer

Replace `YOUR-KEY.pem` with your private-key filename and `YOUR-ELASTIC-IP` with the instance's address. On a Mac/Linux terminal:

```bash
chmod 400 ~/Downloads/YOUR-KEY.pem
ssh -i ~/Downloads/YOUR-KEY.pem ubuntu@YOUR-ELASTIC-IP
```

Check the server fingerprint against AWS instance information when connecting. The Ubuntu login name is `ubuntu`; see [AWS SSH instructions](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/connect-linux-inst-ssh.html).

All commands below run **on the Ubuntu instance**, except those explicitly marked as commands for your own computer.

```bash
whoami
uname -m
cat /etc/os-release
free -h
df -h /
```

Expect `ubuntu`, `x86_64` and Ubuntu. Check available memory and disk space before proceeding. There are no workshop ZIP files to upload.

## 3. Install Docker

On a fresh Ubuntu instance, configure Docker's package repository:

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl python3
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
. /etc/os-release
WORKSHOP_ARCH=$(dpkg --print-architecture)
WORKSHOP_CODENAME=${UBUNTU_CODENAME:-$VERSION_CODENAME}
printf 'Types: deb\nURIs: https://download.docker.com/linux/ubuntu\nSuites: %s\nComponents: stable\nArchitectures: %s\nSigned-By: /etc/apt/keyrings/docker.asc\n' "$WORKSHOP_CODENAME" "$WORKSHOP_ARCH" | sudo tee /etc/apt/sources.list.d/docker.sources >/dev/null
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo systemctl enable --now docker
sudo docker run --rm hello-world
```

If Docker is already installed, check it rather than reinstalling or removing packages blindly. These commands follow [Docker's Ubuntu installation method](https://docs.docker.com/engine/install/ubuntu/). The application supplies its own Python/model dependencies inside the image.

## 4. Build the application from source

Set your actual Elastic IP without a protocol, port or trailing slash. Keep this SSH session open; if reconnecting, set the variables again.

Clone the source, prepare the model assets and build the image on EC2:

```bash
WORKSHOP_IP='YOUR-ELASTIC-IP'
sudo apt-get install -y git python3
git clone https://github.com/graphanalytics/next-word-lab.git "$HOME/next-word-lab-source"
cd "$HOME/next-word-lab-source"
sudo python3 scripts/prepare_runtime.py
python3 scripts/validate_source.py --runtime
sudo python3 scripts/build_image.py --tag next-word-lab:local --version local
WORKSHOP_IMAGE='next-word-lab:local'
```

The large checkpoints are not stored in Git. `prepare_runtime.py` retrieves their exact files from the pinned published image and verifies their hashes; it does not start the application. The build then uses the application source in your checkout. Allow additional disk space for the source image, extracted assets, build cache and new image. See the [source-build guide](docker-build.md) for build and model-test details.

### Prepare the base model

Use the locally built image and a persistent data volume:

```bash
sudo docker volume create next-word-lab-data
sudo docker run --rm --platform linux/amd64 \
  --volume next-word-lab-data:/data \
  "$WORKSHOP_IMAGE" --download-base
```

The image includes the tiny model, checkpoints, teaching files and selected Pass-6 uveitis adapter. The command downloads and verifies the pinned SmolLM2-360M base, about **728 MB**, into the persistent volume. Wait for:

`Pinned SmolLM2 base is cached and verified. Offline use is ready.`

No Hugging Face token or paid model API is normally needed. Do not start a larger-model request while preparing this cache.

Start the app after preparation:

```bash
sudo docker run -d \
  --name next-word-lab \
  --platform linux/amd64 \
  --restart unless-stopped \
  --publish 127.0.0.1:8765:8080 \
  --volume next-word-lab-data:/data \
  --env "ALLOWED_ORIGINS=http://${WORKSHOP_IP}" \
  --env NEXT_WORD_ALLOW_MODEL_DOWNLOAD=0 \
  --env HF_HUB_OFFLINE=1 \
  --log-opt max-size=10m \
  --log-opt max-file=3 \
  "$WORKSHOP_IMAGE"
sudo docker port next-word-lab
curl --retry 20 --retry-connrefused --retry-delay 2 \
  --max-time 15 --fail http://127.0.0.1:8765/healthz
```

Expect `8080/tcp -> 127.0.0.1:8765` and a health response containing `"status":"ok"` and `"mode":"shared-instructor-workspace"`. Docker keeps this [loopback-bound port private](https://docs.docker.com/engine/network/port-publishing/); participants will use Nginx on port 80, not `:8765`.

If the container name already exists, finish active work before stopping/removing that container and repeating the command. Reuse the existing data volume. If migrating an older installation, use its actual populated volume name rather than creating an empty replacement.

The two environment settings disable further automatic model downloads after caching. For cache checks and offline reuse, see [Offline use](offline-use.md).

## 5. Install Nginx and create the workshop login

```bash
sudo apt-get update
sudo apt-get install -y nginx apache2-utils
sudo htpasswd -cB /etc/nginx/next-word.htpasswd workshop
sudo chown root:www-data /etc/nginx/next-word.htpasswd
sudo chmod 640 /etc/nginx/next-word.htpasswd
```

Enter a temporary password at the prompts. All participants will use username **workshop** and that password. Use `-c` only when first creating the file: it overwrites an existing password file. Keep the password out of commands and source files. Nginx checks this [Basic Authentication password file](https://nginx.org/en/docs/http/ngx_http_auth_basic_module.html) before forwarding requests.

Create the proxy configuration. The quoted `NGINX` delimiter keeps Nginx's `$host` and other variables unchanged:

```bash
sudo tee /etc/nginx/sites-available/next-word-lab >/dev/null <<'NGINX'
server {
    listen 80 default_server;
    server_name _;

    auth_basic "Next Word Lab Workshop";
    auth_basic_user_file /etc/nginx/next-word.htpasswd;
    client_max_body_size 256k;

    location / {
        proxy_pass http://127.0.0.1:8765;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header Authorization "";
        proxy_connect_timeout 15s;
        proxy_read_timeout 600s;
        proxy_send_timeout 600s;
    }
}
NGINX
sudo rm -f /etc/nginx/sites-enabled/default
sudo ln -sfn /etc/nginx/sites-available/next-word-lab /etc/nginx/sites-enabled/next-word-lab
sudo nginx -t
```

The `_` name lets this default server handle the IP-based URL. The configuration protects both pages and API calls; the proxy passes the browser's host to the app. See [Nginx proxy documentation](https://nginx.org/en/docs/http/ngx_http_proxy_module.html).

The commands remove only Ubuntu's stock default-site link. If this server hosts other websites, review their configuration first. After `nginx -t` succeeds:

```bash
sudo systemctl enable nginx
sudo systemctl restart nginx
```

Nginx now owns public port 80. Keep Docker bound to `127.0.0.1:8765`; do not expose its port directly and bypass the login.

## 6. Check the login and model calculations

First check the public entry point without credentials:

```bash
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1/healthz
```

Expect **401**. Then provide the username; curl asks for the password:

```bash
curl --max-time 30 --fail -u workshop http://127.0.0.1/healthz
```

Expect application health JSON. On your own computer, test the external route:

```bash
curl --connect-timeout 5 --max-time 30 --fail -u workshop http://YOUR-ELASTIC-IP/healthz
```

Open **http://YOUR-ELASTIC-IP/** from an allowed participant network. Log in and try a next-piece button. Use a private/incognito window to test a fresh login; browsers may remember Basic Authentication credentials.

To check tiny, base and adapted calculations directly on the private backend, run this on EC2:

```bash
python3 - <<'PY'
import json
import urllib.request

base = 'http://127.0.0.1:8765'

def call(path, payload=None):
    data = None if payload is None else json.dumps(payload).encode()
    request = urllib.request.Request(base + path, data=data,
                                    headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=600) as response:
        result = json.load(response)
    if 'error' in result:
        raise RuntimeError(result['error'])
    return result

assert call('/healthz')['status'] == 'ok'
assert call('/api/lab/info')['parameters'] == 1088256
result = call('/api/lab/predict', {
    'prompt': 'Once upon a', 'checkpoint': 10000,
    'temperature': 0, 'generated_ids': []})
assert result['top'] and result['chosen']
for variant in ['base', 'uveitis']:
    result = call('/api/lab/smollm-predict', {
        'prompt': 'Experimental autoimmune uveitis is', 'variant': variant,
        'temperature': 0, 'generated_ids': []})
    assert result['variant'] == variant and result['vocab'] == 49152
print('PASS: tiny, base and uveitis-adapted predictions. No saved weights changed.')
PY
```

The first larger-model calculation loads weights into memory and may be slower. Health alone does not test those calculations.

Before the workshop, rehearse Learning lab steps 1–7, one-piece/12-piece generation, larger-model comparison, and tiny fine-tune/save/reload/delete with disposable text. Prefer instructor-led fine-tuning in this shared workspace; unfinished jobs do not resume after a restart. Larger-model requests queue, so rehearse the intended teaching flow even when a full class rehearsal is unavailable.

## 7. Everyday commands and troubleshooting

```bash
sudo docker ps
sudo docker logs --tail 80 next-word-lab
sudo docker stats --no-stream next-word-lab
sudo docker exec next-word-lab tail -n 80 /tmp/next-word-smollm-worker.log
sudo systemctl status nginx --no-pager
sudo nginx -t
sudo tail -n 50 /var/log/nginx/error.log
```

To change the password without overwriting the file:

```bash
sudo htpasswd -B /etc/nginx/next-word.htpasswd workshop
```

No app restart is required. Participants may need to enter the new password again. To close access after a session, remove the security-group port-80 rule or run `sudo systemctl stop nginx`.

| Symptom | Check |
| --- | --- |
| SSH times out | Instance state/status checks, Elastic-IP association, security-group TCP 22 source and your current public IP |
| Browser times out | Security-group TCP 80 source, host firewall and Nginx service |
| 401 without credentials | Expected; the login is protecting the route |
| 401 with credentials | Username/password and password-file ownership/permissions |
| 502 from Nginx | `sudo docker ps`, app logs and private `http://127.0.0.1:8765/healthz` |
| 403 on buttons after login | `ALLOWED_ORIGINS` must match `http://YOUR-ELASTIC-IP`, without a trailing path; Nginx must forward `Host` |
| Larger-model calculation fails | Worker log, base-cache verification, disk space and memory |
| Slow output | Cold loading, CPU/memory pressure and the serialized worker queue; longer timeouts do not add computing capacity |
| Exit code 137 | Check memory pressure and the host's OOM logs |
| Disk full | Inspect `df -h /` and `sudo docker system df`; retain the saved-model volume |

## 8. Back up and update

Finish active jobs before stopping or replacing the app. To save completed tiny-model fine-tunes during a quiet period:

```bash
mkdir -p "$HOME/next-word-backups"
WORKSHOP_BACKUP="$HOME/next-word-backups/$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -m 700 "$WORKSHOP_BACKUP"
sudo docker stop next-word-lab
sudo docker cp next-word-lab:/data/fine-tuned "$WORKSHOP_BACKUP/fine-tuned"
sudo cp -a /etc/nginx/sites-available/next-word-lab "$WORKSHOP_BACKUP/nginx.conf"
sudo install -m 600 /etc/nginx/next-word.htpasswd "$WORKSHOP_BACKUP/next-word.htpasswd"
sudo docker start next-word-lab
```

Keep the model, source-text and metadata files together. Store an additional copy in approved off-instance storage, or take an appropriate EBS snapshot; an on-instance backup cannot protect against deleting its disk. The password file contains password hashes and belongs in a protected backup, not a public repository. When restoring saved models, preserve the container user's ownership, UID/GID `10001:10001`.

The volume `next-word-lab-data` holds both the reusable base cache and saved fine-tunes. Replacing the container preserves that volume. Do not delete it or run volume-pruning commands against it.

For an update, back up the saved data, review the source changes and rebuild on EC2:

```bash
cd "$HOME/next-word-lab-source"
git pull --ff-only
sudo python3 scripts/prepare_runtime.py
python3 scripts/validate_source.py --runtime
sudo python3 scripts/build_image.py --tag next-word-lab:local --version local
sudo docker stop next-word-lab
sudo docker rm next-word-lab
WORKSHOP_IMAGE='next-word-lab:local'
```

Set `WORKSHOP_IP` again if this is a new SSH session, then repeat the `docker run -d` command in section 4 with the locally built image and **same volume**. Check any changed asset/cache requirements before rebuilding. If the required base changes, prepare its cache before using download-disabled operation. Repeat section 6. Nginx and its password file remain on the host and are unaffected by replacing the app container. `docker restart` restarts the current container; it does not apply a source update.

## 9. Stop the instance and return later

Use **EC2 → Instance state → Stop instance**, after jobs finish. Use **Start instance** on the same instance to return. Do not choose Terminate when you intend to keep it.

With the EBS disk retained, the Docker image, container configuration, data volume, Nginx configuration and password file remain. RAM contents and unfinished jobs are lost. An associated Elastic IP remains the workshop address; an automatically assigned public IPv4 address can change on stop/start. AWS documents these [stop/start effects](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/how-ec2-instance-stop-start-works.html).

Docker and Nginx are enabled at boot. The app uses `--restart unless-stopped` and should restart if it was running before shutdown. If you explicitly stopped the container, start it manually. If needed, reconnect and run:

```bash
sudo systemctl start docker nginx
sudo docker start next-word-lab
sudo docker port next-word-lab
curl --retry 10 --retry-connrefused --retry-delay 2 \
  --max-time 15 --fail http://127.0.0.1:8765/healthz
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1/healthz
```

Expect the private `127.0.0.1:8765` mapping, healthy app JSON and **401** from the Nginx route without credentials. Check the authenticated browser route too. The first larger-model calculation reloads its weights into memory.

If the public address changes, recreate the container with the new `ALLOWED_ORIGINS` value and share the new URL. Restarting alone does not change environment settings. Check whether your administration/participant IP ranges changed before adjusting security-group rules.

Stopping only the container does not stop EC2 compute billing. Stopping an instance retains EBS storage and can leave other resource charges; termination may delete its root disk. Back up the required data before deleting resources.

For local Docker use, storage details and licences, see [Installation and use](installation.md). For changing the image itself, see [Build and test](docker-build.md).
