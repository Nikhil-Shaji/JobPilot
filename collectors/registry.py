from collectors.greenhouse_plugin import GreenhouseCollector
from collectors.university_plugin import UniversityCollector


COLLECTOR_REGISTRY = {

    "greenhouse": GreenhouseCollector,

    "university": UniversityCollector

}