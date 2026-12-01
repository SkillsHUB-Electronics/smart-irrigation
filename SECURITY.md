# Security

## Reporting a problem

Please report security problems privately through **Security → Report a vulnerability** on the GitHub
repository, not in a public issue. Include what you did, what happened and which version.

## What to know when using this project

- The dashboard has **no login and no encryption**. By default it listens only on the Raspberry Pi.
- With `--lan` anyone on the same network can run the pump, change settings, start the camera and see
  saved pictures. Use it only on a network you trust; never expose it to the internet.
- Use SSH keys for remote access and keep private keys, passwords and Wi-Fi details out of the
  repository.
- This is an educational prototype, not a certified safety or control product.
