"""Business errors raised by the delivery use cases.

The HTTP entrypoint maps each error to the contract's ``{code, message}`` body.
"""


class DeliveryError(Exception):
    """Base error of the delivery use cases.

    Args:
        message: Human-readable pt-BR message.
    """

    status: int = 400
    code: str = "DELIVERY_ERROR"
    default_message: str = "Erro na entrega."

    def __init__(self, message: str | None = None) -> None:
        self.message = message or self.default_message
        super().__init__(self.message)


class RouteNotFound(DeliveryError):
    """The route id does not exist (404 ROUTE_NOT_FOUND)."""

    status = 404
    code = "ROUTE_NOT_FOUND"
    default_message = "Rota não encontrada."


class RouteTaken(DeliveryError):
    """The route is assigned to another courier (409 ROUTE_TAKEN)."""

    status = 409
    code = "ROUTE_TAKEN"
    default_message = "Essa rota já foi pega."


class RouteInProgress(DeliveryError):
    """The courier already has a route in progress (409 ROUTE_IN_PROGRESS)."""

    status = 409
    code = "ROUTE_IN_PROGRESS"
    default_message = "Você já tem uma rota em andamento."


class NoCurrentRoute(DeliveryError):
    """There is no route in progress to advance (404 NO_CURRENT_ROUTE)."""

    status = 404
    code = "NO_CURRENT_ROUTE"
    default_message = "Nenhuma rota em andamento."


class InvalidTransition(DeliveryError):
    """The requested status is not the next step (409 INVALID_STATUS_TRANSITION)."""

    status = 409
    code = "INVALID_STATUS_TRANSITION"
    default_message = "Transição de status inválida para a rota atual."


class InvalidPeriod(DeliveryError):
    """The earnings period is not DAY, WEEK or MONTH (400 INVALID_PERIOD)."""

    status = 400
    code = "INVALID_PERIOD"
    default_message = "Período inválido. Use DAY, WEEK ou MONTH."
