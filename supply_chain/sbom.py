"""
Software Bill of Materials (SBOM) Generation

Generate and manage SBOMs in CycloneDX and SPDX formats
for complete software transparency.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Set
from enum import Enum
from datetime import datetime
import hashlib
import json
import uuid


class SBOMFormat(Enum):
    """SBOM format standards."""
    CYCLONEDX_JSON = "cyclonedx_json"
    CYCLONEDX_XML = "cyclonedx_xml"
    SPDX_JSON = "spdx_json"
    SPDX_TAG_VALUE = "spdx_tag_value"


class ComponentType(Enum):
    """Component types."""
    APPLICATION = "application"
    FRAMEWORK = "framework"
    LIBRARY = "library"
    CONTAINER = "container"
    OPERATING_SYSTEM = "operating-system"
    DEVICE = "device"
    FIRMWARE = "firmware"
    FILE = "file"
    DATA = "data"


class ComponentScope(Enum):
    """Component dependency scope."""
    REQUIRED = "required"
    OPTIONAL = "optional"
    EXCLUDED = "excluded"


class HashAlgorithm(Enum):
    """Hash algorithms for integrity verification."""
    MD5 = "MD5"
    SHA1 = "SHA-1"
    SHA256 = "SHA-256"
    SHA384 = "SHA-384"
    SHA512 = "SHA-512"


@dataclass
class ComponentHash:
    """Component hash for integrity."""
    algorithm: HashAlgorithm
    value: str

    def to_dict(self) -> Dict[str, str]:
        """Convert to dictionary."""
        return {
            "alg": self.algorithm.value,
            "content": self.value
        }


@dataclass
class ExternalReference:
    """External reference for component."""
    ref_type: str  # vcs, website, documentation, etc.
    url: str
    comment: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        result = {"type": self.ref_type, "url": self.url}
        if self.comment:
            result["comment"] = self.comment
        return result


@dataclass
class License:
    """Component license."""
    license_id: Optional[str] = None  # SPDX identifier
    name: Optional[str] = None
    url: Optional[str] = None
    text: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        result = {}
        if self.license_id:
            result["id"] = self.license_id
        if self.name:
            result["name"] = self.name
        if self.url:
            result["url"] = self.url
        return result


@dataclass
class SBOMComponent:
    """SBOM component representing a dependency."""
    name: str
    version: str
    component_type: ComponentType = ComponentType.LIBRARY
    group: Optional[str] = None
    description: Optional[str] = None
    scope: ComponentScope = ComponentScope.REQUIRED
    hashes: List[ComponentHash] = field(default_factory=list)
    licenses: List[License] = field(default_factory=list)
    purl: Optional[str] = None  # Package URL
    cpe: Optional[str] = None   # Common Platform Enumeration
    author: Optional[str] = None
    publisher: Optional[str] = None
    supplier: Optional[str] = None
    external_references: List[ExternalReference] = field(default_factory=list)
    properties: Dict[str, str] = field(default_factory=dict)
    dependencies: List[str] = field(default_factory=list)  # List of component names

    @property
    def bom_ref(self) -> str:
        """Generate BOM reference."""
        if self.group:
            return f"{self.group}/{self.name}@{self.version}"
        return f"{self.name}@{self.version}"

    def to_cyclonedx(self) -> Dict[str, Any]:
        """Convert to CycloneDX format."""
        component = {
            "type": self.component_type.value,
            "name": self.name,
            "version": self.version,
            "bom-ref": self.bom_ref
        }

        if self.group:
            component["group"] = self.group
        if self.description:
            component["description"] = self.description
        if self.scope != ComponentScope.REQUIRED:
            component["scope"] = self.scope.value
        if self.purl:
            component["purl"] = self.purl
        if self.cpe:
            component["cpe"] = self.cpe
        if self.author:
            component["author"] = self.author
        if self.publisher:
            component["publisher"] = self.publisher

        if self.hashes:
            component["hashes"] = [h.to_dict() for h in self.hashes]
        if self.licenses:
            component["licenses"] = [{"license": l.to_dict()} for l in self.licenses]
        if self.external_references:
            component["externalReferences"] = [r.to_dict() for r in self.external_references]
        if self.properties:
            component["properties"] = [
                {"name": k, "value": v} for k, v in self.properties.items()
            ]

        return component

    def to_spdx(self) -> Dict[str, Any]:
        """Convert to SPDX format."""
        spdx_id = f"SPDXRef-{self.name.replace('/', '-').replace('@', '-')}-{self.version}"

        package = {
            "SPDXID": spdx_id,
            "name": self.name,
            "versionInfo": self.version,
            "downloadLocation": self.purl or "NOASSERTION"
        }

        if self.description:
            package["description"] = self.description
        if self.supplier:
            package["supplier"] = f"Organization: {self.supplier}"

        if self.hashes:
            package["checksums"] = [
                {
                    "algorithm": h.algorithm.value,
                    "checksumValue": h.value
                }
                for h in self.hashes
            ]

        if self.licenses:
            license_ids = [l.license_id for l in self.licenses if l.license_id]
            if license_ids:
                package["licenseConcluded"] = " AND ".join(license_ids)
            else:
                package["licenseConcluded"] = "NOASSERTION"
        else:
            package["licenseConcluded"] = "NOASSERTION"

        package["licenseDeclared"] = package["licenseConcluded"]
        package["copyrightText"] = "NOASSERTION"

        if self.external_references:
            package["externalRefs"] = [
                {
                    "referenceCategory": "OTHER",
                    "referenceType": ref.ref_type,
                    "referenceLocator": ref.url
                }
                for ref in self.external_references
            ]

        return package


@dataclass
class DependencyRelation:
    """Dependency relationship between components."""
    source: str  # bom-ref of dependent component
    target: str  # bom-ref of dependency
    relationship_type: str = "dependsOn"  # dependsOn, devDependsOn, optionalDependsOn


@dataclass
class SBOMDocument:
    """Complete SBOM document."""
    name: str
    version: str
    components: List[SBOMComponent] = field(default_factory=list)
    dependencies: List[DependencyRelation] = field(default_factory=list)
    serial_number: str = field(default_factory=lambda: f"urn:uuid:{uuid.uuid4()}")
    created: datetime = field(default_factory=datetime.now)
    authors: List[str] = field(default_factory=list)
    tools: List[Dict[str, str]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_cyclonedx(self) -> Dict[str, Any]:
        """Export as CycloneDX JSON."""
        bom = {
            "$schema": "http://cyclonedx.org/schema/bom-1.5.schema.json",
            "bomFormat": "CycloneDX",
            "specVersion": "1.5",
            "serialNumber": self.serial_number,
            "version": 1,
            "metadata": {
                "timestamp": self.created.isoformat(),
                "tools": self.tools or [
                    {"vendor": "BusinessAnalystAgent", "name": "SBOM Generator", "version": "1.0"}
                ],
                "component": {
                    "type": "application",
                    "name": self.name,
                    "version": self.version
                }
            },
            "components": [c.to_cyclonedx() for c in self.components]
        }

        if self.authors:
            bom["metadata"]["authors"] = [{"name": a} for a in self.authors]

        if self.dependencies:
            bom["dependencies"] = self._build_dependency_tree()

        return bom

    def to_spdx(self) -> Dict[str, Any]:
        """Export as SPDX JSON."""
        doc_id = f"SPDXRef-DOCUMENT-{self.name}-{self.version}"

        spdx = {
            "spdxVersion": "SPDX-2.3",
            "dataLicense": "CC0-1.0",
            "SPDXID": "SPDXRef-DOCUMENT",
            "name": f"{self.name}-{self.version}",
            "documentNamespace": f"https://example.com/sbom/{self.name}/{self.version}",
            "creationInfo": {
                "created": self.created.isoformat(),
                "creators": [f"Tool: BusinessAnalystAgent-SBOMGenerator-1.0"] +
                           [f"Person: {a}" for a in self.authors]
            },
            "packages": [c.to_spdx() for c in self.components]
        }

        # Add relationships
        relationships = []
        for dep in self.dependencies:
            relationships.append({
                "spdxElementId": f"SPDXRef-{dep.source}",
                "relatedSpdxElement": f"SPDXRef-{dep.target}",
                "relationshipType": "DEPENDS_ON"
            })

        if relationships:
            spdx["relationships"] = relationships

        return spdx

    def _build_dependency_tree(self) -> List[Dict[str, Any]]:
        """Build CycloneDX dependency tree."""
        dep_map: Dict[str, Set[str]] = {}

        for dep in self.dependencies:
            if dep.source not in dep_map:
                dep_map[dep.source] = set()
            dep_map[dep.source].add(dep.target)

        return [
            {
                "ref": ref,
                "dependsOn": list(deps)
            }
            for ref, deps in dep_map.items()
        ]

    def export(self, format: SBOMFormat) -> str:
        """Export SBOM in specified format."""
        if format == SBOMFormat.CYCLONEDX_JSON:
            return json.dumps(self.to_cyclonedx(), indent=2)
        elif format == SBOMFormat.SPDX_JSON:
            return json.dumps(self.to_spdx(), indent=2)
        elif format == SBOMFormat.CYCLONEDX_XML:
            return self._to_cyclonedx_xml()
        elif format == SBOMFormat.SPDX_TAG_VALUE:
            return self._to_spdx_tag_value()
        else:
            raise ValueError(f"Unsupported format: {format}")

    def _to_cyclonedx_xml(self) -> str:
        """Convert to CycloneDX XML."""
        # Simplified XML generation
        lines = ['<?xml version="1.0" encoding="UTF-8"?>']
        lines.append('<bom xmlns="http://cyclonedx.org/schema/bom/1.5">')
        lines.append(f'  <metadata>')
        lines.append(f'    <timestamp>{self.created.isoformat()}</timestamp>')
        lines.append(f'    <component type="application">')
        lines.append(f'      <name>{self.name}</name>')
        lines.append(f'      <version>{self.version}</version>')
        lines.append(f'    </component>')
        lines.append(f'  </metadata>')
        lines.append('  <components>')
        for comp in self.components:
            lines.append(f'    <component type="{comp.component_type.value}">')
            lines.append(f'      <name>{comp.name}</name>')
            lines.append(f'      <version>{comp.version}</version>')
            if comp.purl:
                lines.append(f'      <purl>{comp.purl}</purl>')
            lines.append('    </component>')
        lines.append('  </components>')
        lines.append('</bom>')
        return '\n'.join(lines)

    def _to_spdx_tag_value(self) -> str:
        """Convert to SPDX tag-value format."""
        lines = []
        lines.append(f"SPDXVersion: SPDX-2.3")
        lines.append(f"DataLicense: CC0-1.0")
        lines.append(f"SPDXID: SPDXRef-DOCUMENT")
        lines.append(f"DocumentName: {self.name}-{self.version}")
        lines.append(f"DocumentNamespace: https://example.com/sbom/{self.name}/{self.version}")
        lines.append(f"Creator: Tool: BusinessAnalystAgent-SBOMGenerator-1.0")
        lines.append(f"Created: {self.created.isoformat()}")
        lines.append("")

        for comp in self.components:
            lines.append(f"##### Package: {comp.name}")
            lines.append(f"PackageName: {comp.name}")
            lines.append(f"SPDXID: SPDXRef-{comp.name.replace('/', '-')}")
            lines.append(f"PackageVersion: {comp.version}")
            lines.append(f"PackageDownloadLocation: {comp.purl or 'NOASSERTION'}")
            lines.append(f"FilesAnalyzed: false")
            lines.append(f"PackageLicenseConcluded: NOASSERTION")
            lines.append(f"PackageLicenseDeclared: NOASSERTION")
            lines.append(f"PackageCopyrightText: NOASSERTION")
            lines.append("")

        return '\n'.join(lines)


class DependencyTree:
    """Build and traverse dependency trees."""

    def __init__(self):
        self.nodes: Dict[str, SBOMComponent] = {}
        self.edges: List[DependencyRelation] = []

    def add_component(self, component: SBOMComponent) -> None:
        """Add component to tree."""
        self.nodes[component.bom_ref] = component

    def add_dependency(
        self,
        source: str,
        target: str,
        relationship_type: str = "dependsOn"
    ) -> None:
        """Add dependency relationship."""
        self.edges.append(DependencyRelation(
            source=source,
            target=target,
            relationship_type=relationship_type
        ))

    def get_dependencies(self, component_ref: str) -> List[SBOMComponent]:
        """Get direct dependencies of a component."""
        dep_refs = [e.target for e in self.edges if e.source == component_ref]
        return [self.nodes[ref] for ref in dep_refs if ref in self.nodes]

    def get_dependents(self, component_ref: str) -> List[SBOMComponent]:
        """Get components that depend on the given component."""
        dependent_refs = [e.source for e in self.edges if e.target == component_ref]
        return [self.nodes[ref] for ref in dependent_refs if ref in self.nodes]

    def get_all_transitive_dependencies(
        self,
        component_ref: str,
        visited: Optional[Set[str]] = None
    ) -> Set[str]:
        """Get all transitive dependencies."""
        if visited is None:
            visited = set()

        if component_ref in visited:
            return visited

        visited.add(component_ref)

        for dep in self.get_dependencies(component_ref):
            self.get_all_transitive_dependencies(dep.bom_ref, visited)

        return visited

    def detect_cycles(self) -> List[List[str]]:
        """Detect circular dependencies."""
        cycles = []
        visited = set()
        rec_stack = set()

        def dfs(node: str, path: List[str]) -> None:
            visited.add(node)
            rec_stack.add(node)
            path.append(node)

            for dep in self.get_dependencies(node):
                if dep.bom_ref not in visited:
                    dfs(dep.bom_ref, path.copy())
                elif dep.bom_ref in rec_stack:
                    # Found cycle
                    cycle_start = path.index(dep.bom_ref)
                    cycles.append(path[cycle_start:] + [dep.bom_ref])

            rec_stack.remove(node)

        for node in self.nodes:
            if node not in visited:
                dfs(node, [])

        return cycles

    def get_depth(self) -> int:
        """Get maximum depth of dependency tree."""
        def depth_from(node: str, visited: Set[str]) -> int:
            if node in visited:
                return 0
            visited.add(node)

            deps = self.get_dependencies(node)
            if not deps:
                return 1

            return 1 + max(depth_from(d.bom_ref, visited.copy()) for d in deps)

        if not self.nodes:
            return 0

        # Find root nodes (no incoming edges)
        all_targets = {e.target for e in self.edges}
        roots = [n for n in self.nodes if n not in all_targets]

        if not roots:
            roots = list(self.nodes.keys())[:1]

        return max(depth_from(r, set()) for r in roots) if roots else 0


class SBOMGenerator:
    """
    Generate SBOMs from various sources.

    Supports parsing package manifests, lock files,
    and container images.
    """

    def __init__(self):
        self.components: List[SBOMComponent] = []
        self.dependency_tree = DependencyTree()

    def parse_package_json(self, content: str) -> List[SBOMComponent]:
        """Parse package.json file."""
        data = json.loads(content)
        components = []

        # Main package
        main_component = SBOMComponent(
            name=data.get("name", "unknown"),
            version=data.get("version", "0.0.0"),
            component_type=ComponentType.APPLICATION,
            description=data.get("description"),
            author=data.get("author") if isinstance(data.get("author"), str) else None
        )
        components.append(main_component)
        self.dependency_tree.add_component(main_component)

        # Dependencies
        for dep_name, version in data.get("dependencies", {}).items():
            comp = self._create_npm_component(dep_name, version, ComponentScope.REQUIRED)
            components.append(comp)
            self.dependency_tree.add_component(comp)
            self.dependency_tree.add_dependency(main_component.bom_ref, comp.bom_ref)

        # Dev dependencies
        for dep_name, version in data.get("devDependencies", {}).items():
            comp = self._create_npm_component(dep_name, version, ComponentScope.OPTIONAL)
            comp.properties["scope"] = "dev"
            components.append(comp)
            self.dependency_tree.add_component(comp)
            self.dependency_tree.add_dependency(
                main_component.bom_ref,
                comp.bom_ref,
                "devDependsOn"
            )

        self.components.extend(components)
        return components

    def _create_npm_component(
        self,
        name: str,
        version: str,
        scope: ComponentScope
    ) -> SBOMComponent:
        """Create npm component."""
        # Clean version string
        clean_version = version.lstrip('^~>=<')

        return SBOMComponent(
            name=name,
            version=clean_version,
            component_type=ComponentType.LIBRARY,
            scope=scope,
            purl=f"pkg:npm/{name}@{clean_version}",
            external_references=[
                ExternalReference(
                    ref_type="website",
                    url=f"https://www.npmjs.com/package/{name}"
                )
            ]
        )

    def parse_requirements_txt(self, content: str) -> List[SBOMComponent]:
        """Parse requirements.txt file."""
        components = []

        for line in content.strip().split('\n'):
            line = line.strip()
            if not line or line.startswith('#'):
                continue

            # Parse package==version or package>=version
            parts = line.replace('>=', '==').replace('<=', '==').replace('~=', '==').split('==')
            name = parts[0].strip()
            version = parts[1].strip() if len(parts) > 1 else "unknown"

            comp = SBOMComponent(
                name=name,
                version=version,
                component_type=ComponentType.LIBRARY,
                purl=f"pkg:pypi/{name}@{version}",
                external_references=[
                    ExternalReference(
                        ref_type="website",
                        url=f"https://pypi.org/project/{name}/"
                    )
                ]
            )
            components.append(comp)
            self.dependency_tree.add_component(comp)

        self.components.extend(components)
        return components

    def parse_go_mod(self, content: str) -> List[SBOMComponent]:
        """Parse go.mod file."""
        components = []
        lines = content.strip().split('\n')

        module_name = None
        in_require = False

        for line in lines:
            line = line.strip()

            if line.startswith('module '):
                module_name = line.split()[1]
            elif line.startswith('require ('):
                in_require = True
            elif line == ')':
                in_require = False
            elif in_require and line:
                parts = line.split()
                if len(parts) >= 2:
                    name = parts[0]
                    version = parts[1]

                    comp = SBOMComponent(
                        name=name,
                        version=version,
                        component_type=ComponentType.LIBRARY,
                        purl=f"pkg:golang/{name}@{version}"
                    )
                    components.append(comp)
                    self.dependency_tree.add_component(comp)

        self.components.extend(components)
        return components

    def generate_sbom(
        self,
        name: str,
        version: str,
        authors: Optional[List[str]] = None
    ) -> SBOMDocument:
        """Generate SBOM document."""
        return SBOMDocument(
            name=name,
            version=version,
            components=self.components,
            dependencies=self.dependency_tree.edges,
            authors=authors or [],
            tools=[
                {
                    "vendor": "BusinessAnalystAgent",
                    "name": "SBOM Generator",
                    "version": "1.0"
                }
            ]
        )

    def calculate_component_hash(
        self,
        content: bytes,
        algorithm: HashAlgorithm = HashAlgorithm.SHA256
    ) -> ComponentHash:
        """Calculate hash for component content."""
        if algorithm == HashAlgorithm.MD5:
            hash_value = hashlib.md5(content).hexdigest()
        elif algorithm == HashAlgorithm.SHA1:
            hash_value = hashlib.sha1(content).hexdigest()
        elif algorithm == HashAlgorithm.SHA256:
            hash_value = hashlib.sha256(content).hexdigest()
        elif algorithm == HashAlgorithm.SHA384:
            hash_value = hashlib.sha384(content).hexdigest()
        elif algorithm == HashAlgorithm.SHA512:
            hash_value = hashlib.sha512(content).hexdigest()
        else:
            hash_value = hashlib.sha256(content).hexdigest()

        return ComponentHash(algorithm=algorithm, value=hash_value)
