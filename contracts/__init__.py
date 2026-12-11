"""Versioned typed contracts: interfaces that stay stable while implementations move.

The contracts import nothing from the project. Current implementations satisfy them by
structure (no inheritance needed), and tests/test_contracts.py proves it. A breaking change
raises the major version.
"""

CONTRACT_VERSION = "1.0.0"
