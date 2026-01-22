#!/usr/bin/env python3
import os
import argparse
import posixpath
import stat
import paramiko
from scp import SCPClient


def create_ssh_client(hostname, username, password=None, port=22, key_file=None, timeout=30):
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    connect_kwargs = {
        "hostname": hostname,
        "username": username,
        "port": port,
        "timeout": timeout,
    }

    if key_file:
        connect_kwargs["key_filename"] = key_file
    else:
        connect_kwargs["password"] = password

    ssh.connect(**connect_kwargs)
    return ssh


def is_remote_dir(ssh, remote_path):
    """
    Check whether remote_path is a directory on the remote host.
    """
    sftp = ssh.open_sftp()
    try:
        attrs = sftp.stat(remote_path)
        return stat.S_ISDIR(attrs.st_mode)
    finally:
        sftp.close()


def download_remote_path(ssh, remote_path, local_path):
    """
    Download a remote file or directory to local_path.
    - If remote_path is a file: save into local_path (dir) with same basename.
    - If remote_path is a dir: copy recursively into local_path/(basename(remote_path)).
    """
    remote_is_dir = is_remote_dir(ssh, remote_path)

    # Normalize local path
    local_path = os.path.abspath(local_path)
    os.makedirs(local_path, exist_ok=True)

    with SCPClient(ssh.get_transport()) as scp:
        if remote_is_dir:
            # Put the directory under local_path using its basename
            dirname = posixpath.basename(remote_path.rstrip("/"))
            target_dir = os.path.join(local_path, dirname)
            os.makedirs(target_dir, exist_ok=True)

            scp.get(remote_path, target_dir, recursive=True)
            return target_dir
        else:
            # Remote is a file â€” download into local dir keeping filename
            filename = posixpath.basename(remote_path)
            target_file = os.path.join(local_path, filename)

            scp.get(remote_path, target_file, recursive=False)
            return target_file


def main():
    parser = argparse.ArgumentParser(
        description="Download a file or directory from remote server using SCP."
    )
    parser.add_argument("-u", "--username", required=True, help="Username for SSH")
    parser.add_argument("-H", "--hostname", required=True, help="Hostname or IP address of the SSH server")
    parser.add_argument("-p", "--password", help="Password for SSH (omit if using key auth)")
    parser.add_argument("-P", "--port", type=int, default=22, help="SSH port (default: 22)")
    parser.add_argument("-k", "--key", dest="key_file", help="Path to private key file (optional)")
    parser.add_argument(
        "-d", "--remote_path", required=True,
        help="Remote file or directory path to download"
    )
    parser.add_argument(
        "local_path", nargs="?", default=".",
        help="Local directory to save the download (default: current directory)"
    )

    args = parser.parse_args()

    ssh_client = create_ssh_client(
        args.hostname,
        args.username,
        password=args.password,
        port=args.port,
        key_file=args.key_file
    )

    try:
        out_path = download_remote_path(ssh_client, args.remote_path, args.local_path)
        print(f"Downloaded successfully to: {out_path}")
    finally:
        ssh_client.close()


if __name__ == "__main__":
    main()
