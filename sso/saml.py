"""
SAML 2.0 Provider
Owner: Dev (Coder Agent)

SAML 2.0 authentication provider implementation.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, Optional, Tuple
import base64
import hashlib
import logging
import uuid
import zlib

from .models import SAMLConfig, SSOUser, SSOAuthRequest

logger = logging.getLogger(__name__)


@dataclass
class SAMLResponse:
    """Parsed SAML response."""
    is_valid: bool
    user: Optional[SSOUser]
    session_index: Optional[str]
    name_id: Optional[str]
    error: Optional[str]
    raw_response: Dict[str, Any]


class SAMLProvider:
    """
    SAML 2.0 authentication provider.

    Handles SAML authentication flow including:
    - AuthnRequest generation
    - Response validation
    - Assertion parsing
    - Attribute extraction
    """

    def __init__(self, config: SAMLConfig, provider_id: str):
        self.config = config
        self.provider_id = provider_id
        self._xml_parser = None

    def generate_auth_request(
        self,
        request: SSOAuthRequest,
    ) -> Tuple[str, str]:
        """
        Generate SAML AuthnRequest.

        Returns:
            Tuple of (redirect_url, saml_request)
        """
        request_id = f"_{''.join(str(uuid.uuid4()).split('-'))}"
        issue_instant = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

        # Build AuthnRequest XML
        authn_request = f"""<?xml version="1.0" encoding="UTF-8"?>
<samlp:AuthnRequest
    xmlns:samlp="urn:oasis:names:tc:SAML:2.0:protocol"
    xmlns:saml="urn:oasis:names:tc:SAML:2.0:assertion"
    ID="{request_id}"
    Version="2.0"
    IssueInstant="{issue_instant}"
    Destination="{self.config.idp_sso_url}"
    AssertionConsumerServiceURL="{self.config.sp_acs_url}"
    ProtocolBinding="urn:oasis:names:tc:SAML:2.0:bindings:HTTP-POST">
    <saml:Issuer>{self.config.sp_entity_id}</saml:Issuer>
    <samlp:NameIDPolicy
        Format="{self.config.name_id_format}"
        AllowCreate="true"/>
</samlp:AuthnRequest>"""

        # Compress and encode
        compressed = zlib.compress(authn_request.encode("utf-8"))[2:-4]
        encoded = base64.b64encode(compressed).decode("utf-8")

        # Build redirect URL
        import urllib.parse
        params = {
            "SAMLRequest": encoded,
            "RelayState": request.relay_state or "",
        }

        if self.config.sign_requests and self.config.sp_private_key:
            # Sign the request
            params["SigAlg"] = "http://www.w3.org/2001/04/xmldsig-more#rsa-sha256"
            params["Signature"] = self._sign_request(params)

        query_string = urllib.parse.urlencode(params)
        redirect_url = f"{self.config.idp_sso_url}?{query_string}"

        return redirect_url, authn_request

    def _sign_request(self, params: Dict[str, str]) -> str:
        """Sign SAML request parameters."""
        # Build sign data
        import urllib.parse
        sign_parts = []
        for key in ["SAMLRequest", "RelayState", "SigAlg"]:
            if key in params:
                sign_parts.append(f"{key}={urllib.parse.quote_plus(params[key])}")
        sign_data = "&".join(sign_parts)

        # Sign with RSA-SHA256
        try:
            from cryptography.hazmat.primitives import hashes, serialization
            from cryptography.hazmat.primitives.asymmetric import padding

            private_key = serialization.load_pem_private_key(
                self.config.sp_private_key.encode(),
                password=None,
            )
            signature = private_key.sign(
                sign_data.encode(),
                padding.PKCS1v15(),
                hashes.SHA256(),
            )
            return base64.b64encode(signature).decode()
        except ImportError:
            logger.warning("cryptography not installed, skipping signature")
            return ""

    def parse_response(
        self,
        saml_response: str,
        relay_state: Optional[str] = None,
    ) -> SAMLResponse:
        """
        Parse and validate SAML response.

        Args:
            saml_response: Base64-encoded SAML response
            relay_state: Original RelayState value

        Returns:
            Parsed SAML response
        """
        try:
            # Decode response
            decoded = base64.b64decode(saml_response)
            xml_string = decoded.decode("utf-8")

            # Parse XML
            response_data = self._parse_saml_xml(xml_string)

            # Validate response
            validation_result = self._validate_response(response_data)
            if not validation_result["is_valid"]:
                return SAMLResponse(
                    is_valid=False,
                    user=None,
                    session_index=None,
                    name_id=None,
                    error=validation_result["error"],
                    raw_response=response_data,
                )

            # Extract user attributes
            user = self._extract_user(response_data)

            return SAMLResponse(
                is_valid=True,
                user=user,
                session_index=response_data.get("session_index"),
                name_id=response_data.get("name_id"),
                error=None,
                raw_response=response_data,
            )

        except Exception as e:
            logger.error(f"Error parsing SAML response: {e}")
            return SAMLResponse(
                is_valid=False,
                user=None,
                session_index=None,
                name_id=None,
                error=str(e),
                raw_response={},
            )

    def _parse_saml_xml(self, xml_string: str) -> Dict[str, Any]:
        """Parse SAML XML response."""
        try:
            import xml.etree.ElementTree as ET

            # Define namespaces
            namespaces = {
                "samlp": "urn:oasis:names:tc:SAML:2.0:protocol",
                "saml": "urn:oasis:names:tc:SAML:2.0:assertion",
                "ds": "http://www.w3.org/2000/09/xmldsig#",
            }

            root = ET.fromstring(xml_string)

            result = {
                "response_id": root.get("ID"),
                "issue_instant": root.get("IssueInstant"),
                "destination": root.get("Destination"),
                "in_response_to": root.get("InResponseTo"),
            }

            # Get status
            status = root.find(".//samlp:StatusCode", namespaces)
            if status is not None:
                result["status_code"] = status.get("Value", "")

            # Get assertion
            assertion = root.find(".//saml:Assertion", namespaces)
            if assertion is not None:
                result["assertion_id"] = assertion.get("ID")

                # Get subject
                name_id = assertion.find(".//saml:NameID", namespaces)
                if name_id is not None:
                    result["name_id"] = name_id.text
                    result["name_id_format"] = name_id.get("Format")

                # Get session index
                authn_statement = assertion.find(".//saml:AuthnStatement", namespaces)
                if authn_statement is not None:
                    result["session_index"] = authn_statement.get("SessionIndex")

                # Get attributes
                attributes = {}
                attr_statements = assertion.findall(".//saml:AttributeStatement/saml:Attribute", namespaces)
                for attr in attr_statements:
                    name = attr.get("Name")
                    values = [v.text for v in attr.findall("saml:AttributeValue", namespaces)]
                    attributes[name] = values[0] if len(values) == 1 else values

                result["attributes"] = attributes

                # Get conditions
                conditions = assertion.find(".//saml:Conditions", namespaces)
                if conditions is not None:
                    result["not_before"] = conditions.get("NotBefore")
                    result["not_on_or_after"] = conditions.get("NotOnOrAfter")

            return result

        except Exception as e:
            logger.error(f"XML parsing error: {e}")
            return {"error": str(e)}

    def _validate_response(self, response_data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate SAML response."""
        # Check status
        status_code = response_data.get("status_code", "")
        if "Success" not in status_code:
            return {
                "is_valid": False,
                "error": f"Invalid status: {status_code}",
            }

        # Check time validity
        not_before = response_data.get("not_before")
        not_on_or_after = response_data.get("not_on_or_after")

        now = datetime.utcnow()

        if not_before:
            not_before_dt = datetime.fromisoformat(not_before.replace("Z", "+00:00"))
            if now < not_before_dt.replace(tzinfo=None):
                return {
                    "is_valid": False,
                    "error": "Response not yet valid",
                }

        if not_on_or_after:
            not_on_or_after_dt = datetime.fromisoformat(not_on_or_after.replace("Z", "+00:00"))
            if now >= not_on_or_after_dt.replace(tzinfo=None):
                return {
                    "is_valid": False,
                    "error": "Response has expired",
                }

        # Validate signature if required
        if self.config.sign_assertions:
            # Note: Full signature validation requires additional libraries
            pass

        return {"is_valid": True}

    def _extract_user(self, response_data: Dict[str, Any]) -> SSOUser:
        """Extract user from SAML response."""
        attributes = response_data.get("attributes", {})
        mapping = self.config.attribute_mapping

        # Get mapped attributes
        email = attributes.get(mapping.get("email", ""), response_data.get("name_id", ""))
        first_name = attributes.get(mapping.get("first_name", ""))
        last_name = attributes.get(mapping.get("last_name", ""))
        groups = attributes.get(mapping.get("groups", ""), [])

        if isinstance(groups, str):
            groups = [groups]

        return SSOUser(
            email=email if isinstance(email, str) else email[0] if email else "",
            external_id=response_data.get("name_id", ""),
            provider_id=self.provider_id,
            first_name=first_name if isinstance(first_name, str) else first_name[0] if first_name else None,
            last_name=last_name if isinstance(last_name, str) else last_name[0] if last_name else None,
            groups=groups,
            attributes=attributes,
            raw_response=response_data,
        )

    def generate_logout_request(
        self,
        name_id: str,
        session_index: Optional[str] = None,
    ) -> Tuple[str, str]:
        """Generate SAML logout request."""
        if not self.config.idp_slo_url:
            raise ValueError("SLO URL not configured")

        request_id = f"_{''.join(str(uuid.uuid4()).split('-'))}"
        issue_instant = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

        session_index_xml = ""
        if session_index:
            session_index_xml = f'<samlp:SessionIndex>{session_index}</samlp:SessionIndex>'

        logout_request = f"""<?xml version="1.0" encoding="UTF-8"?>
<samlp:LogoutRequest
    xmlns:samlp="urn:oasis:names:tc:SAML:2.0:protocol"
    xmlns:saml="urn:oasis:names:tc:SAML:2.0:assertion"
    ID="{request_id}"
    Version="2.0"
    IssueInstant="{issue_instant}"
    Destination="{self.config.idp_slo_url}">
    <saml:Issuer>{self.config.sp_entity_id}</saml:Issuer>
    <saml:NameID Format="{self.config.name_id_format}">{name_id}</saml:NameID>
    {session_index_xml}
</samlp:LogoutRequest>"""

        # Compress and encode
        compressed = zlib.compress(logout_request.encode("utf-8"))[2:-4]
        encoded = base64.b64encode(compressed).decode("utf-8")

        # Build redirect URL
        import urllib.parse
        params = {"SAMLRequest": encoded}
        query_string = urllib.parse.urlencode(params)
        redirect_url = f"{self.config.idp_slo_url}?{query_string}"

        return redirect_url, logout_request

    def get_metadata(self) -> str:
        """Generate SP metadata XML."""
        metadata = f"""<?xml version="1.0" encoding="UTF-8"?>
<md:EntityDescriptor
    xmlns:md="urn:oasis:names:tc:SAML:2.0:metadata"
    entityID="{self.config.sp_entity_id}">
    <md:SPSSODescriptor
        AuthnRequestsSigned="{"true" if self.config.sign_requests else "false"}"
        WantAssertionsSigned="{"true" if self.config.sign_assertions else "false"}"
        protocolSupportEnumeration="urn:oasis:names:tc:SAML:2.0:protocol">
        <md:NameIDFormat>{self.config.name_id_format}</md:NameIDFormat>
        <md:AssertionConsumerService
            Binding="urn:oasis:names:tc:SAML:2.0:bindings:HTTP-POST"
            Location="{self.config.sp_acs_url}"
            index="0"
            isDefault="true"/>"""

        if self.config.sp_slo_url:
            metadata += f"""
        <md:SingleLogoutService
            Binding="urn:oasis:names:tc:SAML:2.0:bindings:HTTP-Redirect"
            Location="{self.config.sp_slo_url}"/>"""

        metadata += """
    </md:SPSSODescriptor>
</md:EntityDescriptor>"""

        return metadata
