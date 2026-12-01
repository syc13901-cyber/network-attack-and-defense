# Security Policy

## Scope and intended use

This repository contains offensive-security course work, including exploit
code, shellcode, network attack scripts, and a minimal PHP webshell. These
artifacts exist **only** for:

- coursework and self-study in an isolated lab;
- defensive research and security education;
- reproducing published SEED Labs exercises.

They must not be used against any system, network, or application without
explicit written authorization from its owner. Running these tools against
third-party systems may violate the law and university policy.

## Lab isolation

Every attack in this repository was performed in one of the following isolated
environments:

- a SEED Ubuntu 20.04 virtual machine with Docker-internal networks;
- a Kali Linux VM and a Windows 7 VM on a VMware NAT subnet;
- a local-only phpStudy/upload-labs instance bound to `localhost`;
- loopback-only port scanning on `127.0.0.1`.

No production system, public website, or third-party host was targeted.

## Reporting a problem

This is a personal course repository, not a supported product. If you find a
mistake that could cause harm when someone follows the instructions (for
example, a command that targets a public address by default), please open an
issue or contact the repository owner. Do not include live credentials,
personal data, or information about systems you do not own.

## Sensitive data

The repository intentionally excludes:

- experiment reports and report-rendered images;
- virtual machine disk images and ISO files;
- browser profiles, cookies, and credentials;
- textbook PDFs and other copyrighted books.

Lab-local IP addresses (such as `10.9.0.x` and `192.168.141.x`) and lab
credentials (such as SEED's default `seed/dees`) are retained only because they
are required to reproduce the exercises inside the isolated VMs.
