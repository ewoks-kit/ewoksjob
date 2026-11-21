import json
import logging
from collections.abc import Mapping
from typing import Any
from typing import Callable
from typing import Optional

import yaml

from .client import submit
from .client.futures import FutureInterface

logger = logging.getLogger(__name__)


def submit_graph(
    graph,
    _convert_graph: Optional[Callable] = None,
    _celery_options: Optional[dict] = None,
    resolve_graph_remotely: Optional[bool] = None,
    load_options: Optional[dict] = None,
    **options,
) -> FutureInterface:
    """Submit a workflow to be executed remotely.

    The client loads the workflow by default, for example from a file. With
    `resolve_graph_remotely`, the worker loads the workflow.

    :param graph: the workflow.
    :param _convert_graph: loads the workflow on the client. Default: load JSON
                           and YAML files.
    :param _celery_options: options of the celery `send_task`, for example `queue`.
    :param resolve_graph_remotely: load the workflow on the worker instead of on the
                                   client, for example a file that only the worker
                                   can read.
    :param load_options: options of the function that loads the workflow.
    :param options: arguments of `ewoks.execute_graph` on the worker.
    """
    if submit is None:
        raise RuntimeError("requires the 'ewoksjob' package")
    if _celery_options is None:
        _celery_options = dict()

    if resolve_graph_remotely:
        deserialized_graph = None
    else:
        if _convert_graph is None:
            _convert_graph = _load_graph
        try:
            deserialized_graph = _convert_graph(graph, load_options=load_options)
            ex = None
        except Exception as e:
            ex = e
            deserialized_graph = None
        if deserialized_graph is None:
            if ex:
                logger.warning(
                    "Failed loading the graph on the client side (%s). Try loading it remotely.",
                    ex,
                )
            else:
                logger.warning(
                    "Failed loading the graph on the client side. Try loading it remotely."
                )

    if deserialized_graph is None:
        options["load_options"] = load_options
    else:
        graph = deserialized_graph

    return submit(args=(graph,), kwargs=options, **_celery_options)


def _load_graph(graph, load_options: Optional[dict] = None) -> Any:
    if isinstance(graph, Mapping):
        return graph
    if not isinstance(graph, str):
        return
    if not graph.endswith((".json", ".yml", ".yaml")):
        return
    with open(graph, "r") as f:
        if graph.endswith(".json"):
            return json.load(f)
        else:
            return yaml.safe_load(f)
