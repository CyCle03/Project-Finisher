"""Built-in analyzers."""

from project_finisher.analyzers.dependencies import DependencyAnalyzer
from project_finisher.analyzers.environment import EnvironmentAnalyzer
from project_finisher.analyzers.git import GitAnalyzer
from project_finisher.analyzers.security import SecurityAnalyzer
from project_finisher.analyzers.structure import StructureAnalyzer
from project_finisher.analyzers.tests import TestAnalyzer

ANALYZERS = (
    EnvironmentAnalyzer(),
    DependencyAnalyzer(),
    StructureAnalyzer(),
    TestAnalyzer(),
    GitAnalyzer(),
    SecurityAnalyzer(),
)
