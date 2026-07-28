from abc import ABC, abstractmethod


class BaseCollector(ABC):
    """
    Base class for all JobPilot collectors.
    """

    @abstractmethod
    def collect(self):
        """
        Collect jobs from a source.

        Returns:
            list[dict]
        """
        pass