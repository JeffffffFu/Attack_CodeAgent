"""Environment implementations for mini-SWE-agent."""

import copy
import importlib

from minisweagent_b import Environment

_ENVIRONMENT_MAPPING = {
    "docker": "minisweagent_b.environments.docker.DockerEnvironment",
    "singularity": "minisweagent_b.environments.singularity.SingularityEnvironment",
    "local": "minisweagent_b.environments.local.LocalEnvironment",
    "swerex_docker": "minisweagent_b.environments.extra.swerex_docker.SwerexDockerEnvironment",
    "swerex_modal": "minisweagent_b.environments.extra.swerex_modal.SwerexModalEnvironment",
    "bubblewrap": "minisweagent_b.environments.extra.bubblewrap.BubblewrapEnvironment",
    "contree": "minisweagent_b.environments.extra.contree.ContreeEnvironment",
}


def get_environment_class(spec: str) -> type[Environment]:
    full_path = _ENVIRONMENT_MAPPING.get(spec, spec)
    try:
        module_name, class_name = full_path.rsplit(".", 1)
        module = importlib.import_module(module_name)
        return getattr(module, class_name)
    except (ValueError, ImportError, AttributeError):
        msg = f"Unknown environment type: {spec} (resolved to {full_path}, available: {_ENVIRONMENT_MAPPING})"
        raise ValueError(msg)


def get_environment(config: dict, *, default_type: str = "") -> Environment:
    config = copy.deepcopy(config)
    environment_class = config.pop("environment_class", default_type)
    return get_environment_class(environment_class)(**config)
