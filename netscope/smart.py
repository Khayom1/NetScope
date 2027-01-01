"""Plain-language, dependency-free connection diagnostics."""
from __future__ import annotations

import socket
import ssl
import time
from http.client import HTTPException
from ipaddress import IPv6Address
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from . import cli


def validate_diagnosis_host(value: str) -> str:
    """Require one hostname/IP, not a URL or a host-and-port authority."""
    message = "Enter a hostname or IP address without a URL, port or scope."
    if not isinstance(value, str):
        raise ValueError(message)
    host = value.strip()
    if (not host or host.startswith("-") or any(char.isspace() or not char.isprintable() for char in host)
            or any(char in host for char in "/?#@[]\\%")):
        raise ValueError(message)
    if ":" in host:
        try:
            IPv6Address(host)
        except ValueError:
            raise ValueError(message) from None
    elif not host.isascii():
        # Request parses the authority before opening HTTPS. Reject ambiguous
        # Unicode delimiters here, before the independent DNS/TCP adapters run.
        try:
            urlsplit("//" + host)
        except ValueError:
            raise ValueError(message) from None
    return host


def _https_authority(host: str) -> str:
    # Only format unscoped IPv6 literals. Socket calls still use the original host.
    if ":" not in host or "%" in host:
        return host
    try:
        IPv6Address(host)
    except ValueError:
        return host
    return f"[{host}]"


def diagnose(host: str = "example.com", timeout: float = 3.0, lang: str = "en") -> dict[str, Any]:
    """Run bounded DNS, TCP, HTTPS and optional ping checks for one host."""
    if not 0.5 <= timeout <= 10:
        raise ValueError("timeout must be between 0.5 and 10 seconds")

    if lang not in ("en", "ru", "tg"):
        raise ValueError("lang must be en, ru or tg")

    host = validate_diagnosis_host(host)
    started = time.perf_counter()
    dns, dns_reason = cli._dns_lookup_with_reason(host)
    tcp = cli.check_port(host, 443, timeout)
    https: dict[str, Any] = {"checked": True, "ok": False}
    https_timed_out = False
    https_certificate_failed = False
    https_tls_failed = False
    https_resolver_failed = False
    https_encoding_failed = False
    https_protocol_failed = False
    https_permission_failed = False
    try:
        request = Request(f"https://{_https_authority(host)}/", method="HEAD",
                          headers={"User-Agent": "NetScope/0.3.0"})
        with urlopen(request, timeout=timeout) as response:
            # A final HTTP status is evidence of a response, not application
            # success. Treat 4xx/5xx consistently whether an adapter returns
            # the response or raises HTTPError.
            code = getattr(response, "status", None)
            if type(code) is not int or not 200 <= code <= 599:
                # Record the protocol outcome before exiting the context.
                # A cleanup failure must not replace it or leak cleanup text.
                https_protocol_failed = True
                https["error"] = "HTTPS exchange did not produce a usable HTTP response"
            else:
                https.update({"ok": True, "status_code": code})
    except HTTPError as exc:
        # urllib raises an HTTPError carrying a response body. Release it
        # without reading the body, even if its final status is unusable.
        # Cleanup cannot replace evidence already received by this request check.
        try:
            if not https["ok"] and not https_protocol_failed:
                if type(exc.code) is int and 200 <= exc.code <= 599:
                    # HTTPError is the adapter's exception shape, not the
                    # HTTP status class: it can carry a redirect or another
                    # non-error response. Preserve the observed numeric code.
                    note = ("The server returned an HTTP error status."
                            if exc.code >= 400 else
                            "The HTTP adapter reported this response through an HTTPError exception.")
                    https.update({"ok": True, "status_code": exc.code, "note": note})
                else:
                    https_protocol_failed = True
                    https["error"] = "HTTPS exchange did not produce a usable HTTP response"
        finally:
            try:
                exc.close()
            except (OSError, HTTPException, ValueError):
                pass
    except (URLError, OSError, ValueError, HTTPException) as exc:
        # The response context can fail while closing after a valid final
        # status was recorded, or after an unusable status was identified.
        # Keep that outcome, not a contradictory cleanup error.
        if not https["ok"] and not https_protocol_failed:
            detail = exc.reason if isinstance(exc, URLError) else exc
            https_timed_out = isinstance(detail, TimeoutError)
            https_certificate_failed = isinstance(detail, ssl.SSLCertVerificationError)
            https_tls_failed = isinstance(detail, ssl.SSLError) and not https_certificate_failed
            https_resolver_failed = isinstance(detail, socket.gaierror)
            https_encoding_failed = isinstance(detail, UnicodeError)
            https_permission_failed = isinstance(detail, PermissionError)
            https_protocol_failed = isinstance(detail, HTTPException)
            # urllib can raise ValueError while setting up the local adapter
            # (for example, parsing a malformed proxy setting), before any
            # usable HTTP response. Do not echo configuration or lose other
            # checks. Unicode and TLS exceptions retain their typed meanings.
            local_value_error = isinstance(detail, ValueError) and not isinstance(detail, (OSError, UnicodeError))
            message = ("HTTPS request could not process local text encoding" if https_encoding_failed
                       else "HTTPS request could not be processed by the local adapter" if local_value_error
                       else "HTTPS request access was denied locally" if https_permission_failed
                       else "HTTPS exchange did not produce a usable HTTP response" if https_protocol_failed
                       else "" if detail is None else str(detail)[:240])
            if not message.strip():
                message = ("HTTPS request timed out" if https_timed_out
                           else "HTTPS request failed without an error description")
            https["error"] = message

    ping = cli.ping_host(host, count=3, timeout=max(1, int(timeout)))
    checks = {"dns": dns, "tcp_443": tcp, "https": https, "ping": ping}
    findings: list[dict[str, str]] = []

    messages = {
        "en": {
            "dns_title": "DNS: the hostname could not be resolved",
            "dns_why": "DNS did not return an address for this host.",
            "dns_action": "Check the hostname, try another network, or compare DNS settings.",
            "dns_permission_title": "DNS: local lookup access was denied",
            "dns_permission_why": "The local resolver reported an access denial. This does not establish that DNS records are absent or that the network is down.",
            "dns_permission_action": "Review device network permissions with its administrator and the independent TCP and HTTPS results. Do not weaken existing permissions.",
            "dns_encoding_title": "DNS: local hostname encoding failed",
            "dns_encoding_why": "The local lookup could not process the hostname encoding. This does not establish that DNS records are missing or that the network is unavailable.",
            "dns_encoding_action": "Check the hostname and local text encoding; review the independent TCP and HTTPS results.",
            "dns_resolver_failure_title": "DNS: the system resolver reported a failure",
            "dns_resolver_failure_why": "The resolver itself reported a failure. This does not show that the hostname is wrong.",
            "dns_temporary_title": "DNS: temporary resolution failure",
            "dns_temporary_why": "The system resolver reported a temporary error while looking up the hostname.",
            "dns_retry_action": "Try again. If it persists, check the network connection and DNS settings.",
            "dns_timeout_title": "DNS: the lookup timed out",
            "dns_timeout_why": "The system reported a timeout while looking up the hostname.",
            "dns_https_title": "HTTPS responded despite a local DNS failure",
            "dns_https_why": "The local DNS check failed, but the HTTPS request received an HTTP response. The checks can use different paths.",
            "dns_tcp_title": "TCP port 443 was reachable despite a local DNS failure",
            "dns_tcp_why": "The separate TCP check connected, but the HTTPS request still failed. A TCP connection does not show that the HTTPS service works.",
            "dns_tcp_action": "Check the HTTPS service and review local DNS settings if the lookup keeps failing.",
            "dns_https_action": "Use the HTTP status to assess the request. If the DNS failure repeats, review local DNS and proxy settings.",

            "https_resolver_title": "HTTPS reported a name-resolution error",
            "https_resolver_why": "The HTTPS adapter reported a name-resolution error before a usable HTTP response. The failed name may belong to a different request path, such as a configured proxy; this does not establish that the separately tested hostname has no DNS record.",
            "https_resolver_action": "Review the independent DNS and TCP observations and the normal HTTPS or proxy configuration. Keep certificate verification enabled.",
            "https_tls_title": "HTTPS reported a TLS error",
            "https_tls_why": "The HTTPS adapter reported a TLS error without recording a usable HTTP response. This does not establish a certificate verification failure, remote outage, or specific cause.",
            "https_tls_action": "Review the separate DNS and TCP results and check the normal service or proxy configuration. Keep certificate verification enabled.",
            "https_permission_title": "HTTPS: local request access was denied",
            "https_permission_why": "The local HTTPS adapter reported access denial. No usable HTTP response was recorded; this does not establish a remote outage or certificate failure.",
            "https_permission_action": "Review device network permissions with its administrator and the separate DNS and TCP results. Do not weaken permissions.",
            "https_protocol_title": "HTTPS did not produce a usable HTTP response",
            "https_protocol_why": "The HTTP exchange failed before a usable response was returned. The error does not establish a remote outage or a certificate failure.",
            "https_protocol_action": "Review the separate DNS and TCP results and check the service or proxy normally. Keep certificate verification enabled.",
            "https_encoding_title": "HTTPS reported a local text encoding error",
            "https_encoding_why": "The local HTTPS check could not process text encoding. No HTTP status was recorded; this does not establish a remote service or certificate failure.",
            "https_encoding_action": "Check the hostname and local text encoding. Keep certificate verification enabled and review the separate DNS and TCP results.",
            "https_failed_title": "TCP port 443 was reachable, but HTTPS failed",
            "https_failed_why": "DNS resolved the host and the TCP check connected, but the HTTPS request did not succeed.",
            "https_failed_action": "Check the device's date and time, HTTPS proxy settings, and whether the service is working.",
            "https_certificate_title": "TCP port 443 was reachable, but HTTPS certificate verification failed",
            "https_certificate_independent_title": "The separate HTTPS request reported a certificate verification failure",
            "https_certificate_why": "The HTTPS request could not verify the certificate. The exception alone does not establish whether the cause is an expired certificate, hostname mismatch or a trust configuration problem.",
            "https_certificate_action": "Check the device date and time and the service certificate or ask the administrator. Keep certificate verification enabled.",
            "https_timeout_title": "TCP port 443 was reachable, but the HTTPS request timed out",
            "https_timeout_independent_title": "The separate HTTPS request timed out",
            "https_timeout_independent_why": "The HTTPS request reached its local time limit without a usable HTTP response. This alone does not establish which service or network component caused the timeout.",
            "https_timeout_why": "The separate TCP check connected, but the HTTPS request reached its time limit.",
            "https_timeout_action": "Try again. If only this service keeps timing out, check its status.",
            "tcp_resolver_title": "TCP: the direct connection reported a name-resolution error",
            "tcp_resolver_why": "The direct TCP adapter reported a name-resolution error before a connection was established. This does not establish that the remote port is closed or that the separate DNS lookup failed.",
            "tcp_resolver_action": "Review the separate DNS and HTTPS observations and the normal hostname or resolver configuration.",
            "tcp_refusal_title": "TCP: the direct connection reported a refusal",
            "tcp_refusal_why": "The direct TCP adapter reported a refusal for this attempt. That does not establish the cause, which component refused it, or whether the separate HTTPS path works.",
            "tcp_refusal_action": "Review the independent DNS and HTTPS results and the normal network or service configuration.",
            "tcp_timeout_title": "TCP: the direct connection timed out",
            "tcp_timeout_why": "The direct TCP check reached its time limit without establishing a connection. That does not establish a remote refusal, closed port, or service outage.",
            "tcp_timeout_action": "Review the separate DNS and HTTPS results and the normal network or service configuration if the timeout repeats.",
            "tcp_permission_title": "TCP: local connection access was denied",
            "tcp_permission_why": "The local socket returned an access-denied error. This does not establish whether the remote port is open or closed.",
            "tcp_permission_action": "Review the device's network permissions with its administrator and use the separate DNS and HTTPS results. Do not weaken existing permissions.",
            "tcp_encoding_title": "TCP: local hostname encoding failed",
            "tcp_encoding_why": "The direct TCP check reported a local hostname encoding failure. It does not establish that port 443 is closed or unreachable.",
            "tcp_encoding_action": "Check the hostname and local text encoding; review the separate DNS and HTTPS results.",
            "tcp_failed_title": "NetScope could not reach TCP port 443",
            "tcp_failed_why": "DNS resolved the host, but the TCP check could not connect and the HTTPS request did not succeed.",
            "tcp_failed_action": "Check if the service is online and whether your network, firewall, or VPN allows the connection.",
            "tcp_https_title": "HTTPS responded, but the direct TCP check failed",
            "tcp_https_why": "The direct check could not connect to TCP port 443, but the separate HTTPS request received an HTTP response. The checks can use different paths.",
            "tcp_https_action": "Use the HTTP status to assess the request. If an app needs a direct connection, review its network and HTTPS proxy settings.",
            "healthy_title": "The secure connection is reachable",
            "healthy_why": "NetScope resolved the host and received an HTTP response over HTTPS. This does not establish that the website is safe or that a full page loads.",
            "healthy_action": "If an app still fails, check that app's own server, account, proxy, or configuration.",
            "http_title": "The HTTPS request returned HTTP {code}",
            "http_why": "An HTTP error response is not proof that the connection failed, but the request did not succeed.",
            "http_redirect_why": "The check ended on a redirect and did not receive a final response from the destination.",
            "http_redirect_action": "Open the original address in a browser to check whether the final page loads.",
            "http_300_why": "HTTP 300 reports multiple choices for the resource. This response does not establish that an alternative was selected or that a complete page loads.",
            "http_300_action": "Open the original address normally and select the intended alternative if the service offers one.",
            "http_304_why": "HTTP 304 reports Not Modified, normally in response to a conditional request. This status does not verify stored content or that a complete page loads.",
            "http_304_action": "If you need a complete page load, open the original address normally. NetScope recorded only the response status.",
            "http_4xx": "Check the URL and whether the service requires access or sign-in.",
            "http_401_why": "The HTTPS server reported that this request lacks valid authentication for the resource. This is not a connection failure.",
            "http_401_action": "Open the service normally and check whether sign-in is required. NetScope did not attempt to sign in.",
            "http_403_why": "The HTTPS server understood the request but refused it. The response alone does not identify the access rule or reason.",
            "http_403_action": "Check whether you have permission to use this resource, or ask the service administrator.",
            "http_404_why": "The HTTPS server responded but reported that it could not find the page at this address.",
            "http_404_action": "Check the URL or open a known working page on the same site.",
            "http_405_why": "HTTP 405 indicates that the resource did not allow the method of the request that received this response. NetScope starts with HEAD, but the HTTP adapter may use a different method after a redirect.",
            "http_405_action": "Open the original address in a browser to see whether the page loads normally. This diagnosis does not verify a complete page load.",
            "http_407_why": "The HTTPS response reports that the proxy requires valid authentication for this request. It does not establish that the destination service requires sign-in.",
            "http_407_action": "Check your configured proxy or ask its administrator. NetScope did not attempt proxy authentication.",
            "http_408_why": "The server reported that it did not receive a complete request in time. NetScope did receive an HTTPS response; this is not the same as its local HTTPS timeout.",
            "http_408_action": "Try again later. If the response recurs, check the service's status; the response alone does not identify which part of the path delayed the request.",
            "http_410_why": "The HTTPS response reports that this resource is no longer available at the requested address and that the condition is likely permanent. This does not establish that the whole site is offline.",
            "http_410_action": "Check for a current address or contact the service operator rather than repeatedly testing the old address.",
            "http_429_why": "The server reported too many requests in a short time. HTTPS responded, but the service limited this request.",
            "http_429_action": "Wait before trying again. Follow any retry guidance from the service.",
            "http_502_why": "The HTTPS response reports that a gateway or proxy received an invalid response from an upstream server. It does not establish which upstream component failed or whether your own connection caused the error.",
            "http_502_action": "Check the service status and try again later. If the error persists, report the recorded HTTP 502 to the service operator.",
            "http_503_why": "The site answered over HTTPS but reported that it is temporarily unable to handle the request.",
            "http_503_action": "Retry later. Check the service status or follow its guidance on when to retry.",
            "http_504_why": "NetScope received an HTTPS response. The service says its gateway or proxy did not get a timely reply from another server.",
            "http_504_action": "Check the service's status and try again later.",
            "http_5xx": "Retry later or check the service's status.",
            "loss_title": "Packet loss was reported by ping",
            "loss_why": "{loss}% packet loss can cause delays or interruptions.",
            "loss_action": "Repeat the test; compare Wi-Fi/mobile data and move closer to the access point.",
            "ping_no_replies_title": "Ping reported no replies",
            "ping_no_replies_why": "The ping summary reported 100% packet loss for this check.",
            "ping_measurements_error_title": "Ping reported measurements despite an error",
            "ping_measurements_error_why": "The local ping command ended with an error, but its summary contains usable measurements. This does not establish that ping completed successfully.",
            "ping_no_measurements_title": "Ping measurements unavailable",
            "ping_no_measurements_why": "The local ping command returned zero, but no usable loss or reply timing was parsed. This does not establish zero packet loss.",
            "ping_interrupted_title": "Local ping command was interrupted",
            "ping_windows_interrupted_why": "Windows reported that the local ping command was interrupted by a console control event. Recorded measurements may cover only part of the check.",
            "ping_interrupted_why": "The local ping process ended with a negative return code, indicating signal termination on POSIX. Recorded measurements may cover only part of the check.",
            "ping_inconclusive_title": "Ping result is inconclusive",
            "ping_inconclusive_why": "The local ping command ended with an error and did not report a packet-loss summary.",
            "ping_inconclusive_action": "Review the recorded ping output. Use the DNS, TCP and HTTPS results to assess the connection.",
            "ping_title": "Ping was unavailable or blocked",
            "ping_why": "The ping command did not receive replies.",
            "ping_missing_title": "Local ping command not found",
            "ping_permission_title": "Device denied permission to run ping",
            "ping_timeout_title": "Local ping command timed out",
            "ping_missing_why": "The local ping command was not found.",
            "ping_missing_action": "Use the DNS, TCP and HTTPS results. To test ping separately, check that the ping utility is installed.",
            "ping_permission_why": "Permission to start the local ping command was denied.",
            "ping_permission_action": "Use the DNS, TCP and HTTPS results. If ping is necessary, ask the device administrator whether it is allowed.",
            "ping_timeout_why": "The local ping command reached its time limit.",
            "ping_timeout_action": "Repeat the ping check or use the DNS, TCP and HTTPS results.",
            "ping_start_title": "Local ping command could not be started",
            "ping_start_why": "The operating system could not launch the local ping utility; no loss or round-trip measurement is available.",
            "ping_start_action": "Use the DNS, TCP and HTTPS results; check the local ping utility separately.",
            "ping_encode_title": "Ping arguments could not be encoded",
            "ping_encode_why": "A local encoding error occurred when preparing the ping command. No packet-loss measurement is available.",
            "ping_encode_action": "Check the hostname and local encoding; use the DNS, TCP and HTTPS results.",
            "ping_decode_title": "Ping output could not be read",
            "ping_decode_why": "The local ping output could not be decoded. No packet-loss measurement is available.",
            "ping_decode_action": "Use the DNS, TCP and HTTPS results; check the local terminal encoding.",
            "ping_action": "This alone does not mean the internet is down; some networks block ICMP. Use the DNS, TCP and HTTPS results.",
            "latency_title": "Ping latency is high",
            "latency_why": "Average round-trip time was {avg} ms.",
            "latency_action": "Try a closer server, pause large downloads, or compare another network."
        },
        "ru": {
            "dns_title": "DNS: не удалось определить IP-адрес сайта",
            "dns_why": "DNS не вернул IP-адрес для этого имени хоста.",
            "dns_action": "Проверьте адрес сайта, попробуйте другую сеть или сравните настройки DNS.",
            "dns_permission_title": "DNS: локальный доступ к разрешению имени запрещён",
            "dns_permission_why": "Локальная служба разрешения имён сообщила об отказе в доступе. Это не доказывает отсутствие записей DNS или недоступность сети.",
            "dns_permission_action": "Уточните сетевые разрешения устройства у администратора и изучите отдельные результаты TCP и HTTPS. Не ослабляйте действующие разрешения.",
            "dns_encoding_title": "DNS: локальная ошибка кодировки имени узла",
            "dns_encoding_why": "Локальная проверка не смогла обработать кодировку имени узла. Это не доказывает отсутствие записей DNS или недоступность сети.",
            "dns_encoding_action": "Проверьте имя узла и локальную кодировку текста, а также отдельные результаты TCP и HTTPS.",
            "dns_resolver_failure_title": "DNS: ошибка системной службы DNS",
            "dns_resolver_failure_why": "Системная служба DNS сообщила об ошибке. Это не означает, что имя хоста неверно.",
            "dns_temporary_title": "DNS: временная ошибка при определении адреса",
            "dns_temporary_why": "Системная служба DNS сообщила о временной ошибке при поиске IP-адреса.",
            "dns_retry_action": "Повторите проверку. Если ошибка повторяется, проверьте подключение и настройки DNS.",
            "dns_timeout_title": "DNS: истекло время ожидания",
            "dns_timeout_why": "Система сообщила, что время ожидания при поиске IP-адреса истекло.",
            "dns_https_title": "HTTPS ответил, несмотря на ошибку локального DNS",
            "dns_https_why": "Локальная проверка DNS не удалась, но запрос HTTPS получил ответ HTTP. Проверки могут выполняться по разным путям.",
            "dns_tcp_title": "TCP-порт 443 был доступен несмотря на ошибку локальной проверки DNS",
            "dns_tcp_why": "Отдельная проверка TCP установила соединение, но запрос HTTPS не удался. Соединение по TCP не подтверждает работу HTTPS.",
            "dns_tcp_action": "Проверьте работу HTTPS. Если ошибка DNS повторяется, проверьте локальные настройки DNS.",
            "dns_https_action": "Оцените запрос по коду HTTP. Если ошибка DNS повторяется, проверьте локальные настройки DNS и прокси.",

            "https_resolver_title": "HTTPS сообщил об ошибке разрешения имени",
            "https_resolver_why": "Адаптер HTTPS сообщил об ошибке разрешения имени до получения пригодного ответа HTTP. Ошибка может относиться к другому пути запроса, например настроенному прокси; она не доказывает отсутствие записи DNS у отдельно проверенного имени.",
            "https_resolver_action": "Изучите отдельные результаты DNS и TCP и обычные настройки HTTPS или прокси. Не отключайте проверку сертификатов.",
            "https_tls_title": "HTTPS сообщил об ошибке TLS",
            "https_tls_why": "Адаптер HTTPS сообщил об ошибке TLS без пригодного ответа HTTP. Это не доказывает сбой проверки сертификата, недоступность сервиса или конкретную причину.",
            "https_tls_action": "Изучите отдельные результаты DNS и TCP и проверьте обычные настройки сервиса или прокси. Не отключайте проверку сертификатов.",
            "https_permission_title": "HTTPS: локальный доступ к запросу запрещён",
            "https_permission_why": "Локальный адаптер HTTPS сообщил об отказе в доступе. Пригодный ответ HTTP не получен; это не доказывает недоступность сервиса или сбой сертификата.",
            "https_permission_action": "Уточните разрешения сети у администратора устройства и изучите отдельные результаты DNS и TCP. Не ослабляйте разрешения.",
            "https_protocol_title": "HTTPS не получил пригодный ответ HTTP",
            "https_protocol_why": "Обмен HTTP завершился без пригодного ответа. Ошибка не доказывает недоступность сервиса или сбой сертификата.",
            "https_protocol_action": "Изучите отдельные результаты DNS и TCP, проверьте работу сервиса или прокси обычным способом. Не отключайте проверку сертификатов.",
            "https_encoding_title": "HTTPS сообщил о локальной ошибке кодировки текста",
            "https_encoding_why": "Локальная проверка HTTPS не смогла обработать кодировку текста. HTTP-статус не получен; это не доказывает сбой сервиса или сертификата.",
            "https_encoding_action": "Проверьте имя хоста и локальную кодировку. Не отключайте проверку сертификатов; изучите отдельные результаты DNS и TCP.",
            "https_failed_title": "TCP-порт 443 доступен, но запрос HTTPS завершился ошибкой",
            "https_failed_why": "DNS определил адрес, и проверка TCP подключилась к серверу, но запрос HTTPS не удался.",
            "https_failed_action": "Проверьте дату и время на устройстве, настройки HTTPS-прокси и состояние сервиса.",
            "https_certificate_title": "TCP-порт 443 доступен, но проверка сертификата HTTPS не удалась",
            "https_certificate_independent_title": "Отдельный запрос HTTPS сообщил об ошибке проверки сертификата",
            "https_certificate_why": "При запросе HTTPS не удалось проверить сертификат. Само исключение не определяет, истёк ли срок сертификата, не совпадает ли имя или есть ли проблема с настройками доверия.",
            "https_certificate_action": "Проверьте дату и время устройства и сертификат сервиса или обратитесь к администратору. Не отключайте проверку сертификатов.",
            "https_timeout_title": "TCP-порт 443 доступен, но истекло время ожидания запроса HTTPS",
            "https_timeout_independent_title": "Истекло время ожидания отдельного запроса HTTPS",
            "https_timeout_independent_why": "Истекло локальное время ожидания запроса HTTPS без пригодного HTTP-ответа. Это само по себе не определяет, какой сервис или компонент сети вызвал задержку.",
            "https_timeout_why": "Отдельная проверка TCP установила соединение, но время ожидания запроса HTTPS истекло.",
            "https_timeout_action": "Повторите попытку. Если время ожидания истекает только у этого сервиса, проверьте его состояние.",
            "tcp_resolver_title": "TCP: прямое подключение сообщило об ошибке разрешения имени",
            "tcp_resolver_why": "Адаптер прямого TCP-подключения сообщил об ошибке разрешения имени до установления соединения. Это не доказывает, что удалённый порт закрыт или отдельная проверка DNS не удалась.",
            "tcp_resolver_action": "Изучите отдельные результаты DNS и HTTPS и обычные настройки имени узла или службы DNS.",
            "tcp_refusal_title": "TCP: прямое подключение сообщило об отказе",
            "tcp_refusal_why": "Адаптер прямого TCP-подключения сообщил об отказе в этой попытке. Это не определяет причину, отказавший компонент или работоспособность отдельного пути HTTPS.",
            "tcp_refusal_action": "Изучите отдельные результаты DNS и HTTPS и обычную конфигурацию сети или службы.",
            "tcp_timeout_title": "TCP: истекло время прямого подключения",
            "tcp_timeout_why": "Прямая проверка TCP не установила соединение за отведённое время. Это не доказывает отказ удалённого узла, закрытый порт или недоступность сервиса.",
            "tcp_timeout_action": "Изучите отдельные результаты DNS и HTTPS и обычные настройки сети или сервиса, если ошибка повторяется.",
            "tcp_permission_title": "TCP: локальный доступ к соединению запрещён",
            "tcp_permission_why": "Локальный сокет сообщил об отказе в доступе. Это не позволяет определить, открыт или закрыт удалённый порт.",
            "tcp_permission_action": "Уточните сетевые разрешения устройства у администратора и изучите отдельные результаты DNS и HTTPS. Не ослабляйте действующие разрешения.",
            "tcp_encoding_title": "TCP: локальная ошибка кодировки имени узла",
            "tcp_encoding_why": "Прямая проверка TCP сообщила о локальной ошибке кодировки имени узла. Это не доказывает, что порт 443 закрыт или недоступен.",
            "tcp_encoding_action": "Проверьте имя узла и локальную кодировку текста, затем отдельные результаты DNS и HTTPS.",
            "tcp_failed_title": "Соединиться с TCP-портом 443 не удалось",
            "tcp_failed_why": "DNS определил адрес, но проверка TCP не смогла подключиться, а запрос HTTPS не удался.",
            "tcp_failed_action": "Проверьте, работает ли сервис и разрешено ли подключение в настройках сети, брандмауэра или VPN.",
            "tcp_https_title": "HTTPS ответил, но прямая проверка TCP не удалась",
            "tcp_https_why": "Прямое подключение к TCP-порту 443 не удалось, но отдельный запрос HTTPS получил ответ HTTP. Проверки могут выполняться по разным путям.",
            "tcp_https_action": "Оцените запрос по коду HTTP. Если приложению нужно прямое подключение, проверьте его настройки сети и HTTPS-прокси.",
            "healthy_title": "Защищённое соединение доступно",
            "healthy_why": "NetScope определил адрес сайта и получил ответ HTTP по HTTPS. Это не доказывает безопасность сайта и не подтверждает, что страница загружается полностью.",
            "healthy_action": "Если приложение всё ещё не работает, проверьте его сервер, учётную запись, прокси и настройки.",
            "http_title": "На запрос HTTPS получен ответ HTTP {code}",
            "http_why": "Код ошибки HTTP не означает, что соединение не установилось, но запрос не выполнен успешно.",
            "http_redirect_why": "Проверка завершилась перенаправлением: NetScope не получил итогового ответа от целевого адреса.",
            "http_redirect_action": "Откройте исходный адрес в браузере и проверьте, загружается ли конечная страница.",
            "http_300_why": "HTTP 300 сообщает, что для ресурса есть несколько вариантов. Этот ответ не подтверждает выбор одного из вариантов или полную загрузку страницы.",
            "http_300_action": "Откройте исходный адрес обычным способом и выберите нужный вариант, если сервис предлагает выбор.",
            "http_304_why": "HTTP 304 сообщает Not Modified («Не изменено»), обычно в ответ на условный запрос. Этот код не подтверждает сохранённое содержимое или полную загрузку страницы.",
            "http_304_action": "Если нужна полная загрузка страницы, откройте исходный адрес обычным способом. NetScope зафиксировал только код ответа.",
            "http_4xx": "Проверьте URL и выясните, нужен ли доступ или вход в аккаунт.",
            "http_401_why": "Сервер сообщил по HTTPS, что у запроса нет действительной аутентификации для ресурса. Это не сбой соединения.",
            "http_401_action": "Откройте сервис обычным способом и проверьте, требуется ли вход. NetScope не пытался войти в аккаунт.",
            "http_403_why": "Сервер HTTPS понял запрос, но отказался его выполнить. Сам ответ не указывает правило доступа или причину.",
            "http_403_action": "Проверьте, разрешён ли вам доступ к ресурсу, или обратитесь к администратору сервиса.",
            "http_404_why": "Сервер ответил по HTTPS, но сообщил, что страница по этому адресу не найдена.",
            "http_404_action": "Проверьте URL или откройте другую страницу сайта, которая точно работает.",
            "http_405_why": "Ответ HTTP 405 сообщает, что для ресурса не разрешён метод запроса, на который получен этот ответ. NetScope начинает проверку с HEAD, но HTTP-адаптер может использовать другой метод после перенаправления.",
            "http_405_action": "Откройте исходный адрес в браузере и проверьте, загружается ли страница. Эта диагностика не подтверждает полную загрузку страницы.",
            "http_407_why": "Ответ HTTPS сообщает, что прокси требует действительной аутентификации для этого запроса. Это не означает, что целевой сервис требует входа в аккаунт.",
            "http_407_action": "Проверьте настройки прокси или обратитесь к его администратору. NetScope не пытался аутентифицироваться на прокси.",
            "http_408_why": "Сервер сообщил, что не получил полный запрос вовремя. NetScope получил ответ HTTPS; это не то же самое, что локальное истечение времени ожидания HTTPS.",
            "http_408_action": "Повторите попытку позже. Если ответ повторяется, проверьте состояние сервиса; сам ответ не показывает, на каком участке возникла задержка.",
            "http_410_why": "Ответ HTTPS сообщает, что ресурс больше недоступен по запрошенному адресу и это, вероятно, постоянное состояние. Это не означает, что весь сайт недоступен.",
            "http_410_action": "Проверьте актуальный адрес или обратитесь к оператору сервиса вместо повторных проверок старого адреса.",
            "http_429_why": "Сервер сообщил, что за короткое время поступило слишком много запросов. Ответ HTTPS получен, но сервис ограничил запрос.",
            "http_429_action": "Подождите перед повторной попыткой. Если сервис указал время ожидания, соблюдайте его.",
            "http_502_why": "Ответ HTTPS сообщает, что шлюз или прокси получил некорректный ответ от вышестоящего сервера. Он не устанавливает, какой компонент отказал или была ли причиной ваша связь.",
            "http_502_action": "Проверьте состояние сервиса и повторите попытку позже. Если ошибка повторяется, сообщите оператору сервиса записанный код HTTP 502.",
            "http_503_why": "Сайт ответил по HTTPS, но сообщил, что временно не может обработать запрос.",
            "http_503_action": "Повторите попытку позже. Проверьте состояние сервиса или его рекомендации о том, когда повторить попытку.",
            "http_504_why": "NetScope получил ответ HTTPS. Сервис сообщил, что его шлюз или прокси не дождался ответа от другого сервера.",
            "http_504_action": "Проверьте состояние сервиса и повторите попытку позже.",
            "http_5xx": "Повторите попытку позже или проверьте состояние сервиса.",
            "loss_title": "Ping обнаружил потерю пакетов",
            "loss_why": "Потеря пакетов {loss}% может вызывать задержки и обрывы.",
            "loss_action": "Повторите проверку, сравните Wi-Fi и мобильную сеть, приблизьтесь к роутеру.",
            "ping_no_replies_title": "Ping сообщил, что ответов не было",
            "ping_no_replies_why": "По результатам этой проверки ping потеряно 100% пакетов.",
            "ping_measurements_error_title": "Ping сообщил измерения, несмотря на ошибку",
            "ping_measurements_error_why": "Локальная команда ping завершилась с ошибкой, но в её сводке есть пригодные измерения. Это не подтверждает успешное завершение ping.",
            "ping_no_measurements_title": "Измерения ping недоступны",
            "ping_no_measurements_why": "Команда ping вернула нулевой код, но пригодные данные о потерях или времени ответа не распознаны. Это не означает отсутствие потерь.",
            "ping_interrupted_title": "Локальная команда ping прервана",
            "ping_windows_interrupted_why": "Windows сообщает, что выполнение локальной команды ping прервано событием консоли. Измерения могут охватывать только часть проверки.",
            "ping_interrupted_why": "Локальный процесс ping завершился с отрицательным кодом, что в POSIX означает завершение по сигналу. Записанные измерения могут относиться только к части проверки.",
            "ping_inconclusive_title": "Результат ping неопределён",
            "ping_inconclusive_why": "Команда ping завершилась с ошибкой и не выдала сводку о потерях пакетов.",
            "ping_inconclusive_action": "Посмотрите вывод ping. Для оценки соединения используйте результаты DNS, TCP и HTTPS.",
            "ping_title": "Ping недоступен или заблокирован",
            "ping_why": "Команда ping не получила ответов.",
            "ping_missing_title": "Команда ping не найдена",
            "ping_permission_title": "Устройство не разрешило запустить ping",
            "ping_timeout_title": "Время ожидания команды ping истекло",
            "ping_missing_why": "Локальная команда ping не найдена.",
            "ping_missing_action": "Используйте результаты DNS, TCP и HTTPS. Для отдельной проверки убедитесь, что утилита ping установлена.",
            "ping_permission_why": "Система запретила запуск локальной команды ping.",
            "ping_permission_action": "Используйте результаты DNS, TCP и HTTPS. Если нужен ping, уточните у администратора устройства, разрешён ли он.",
            "ping_timeout_why": "У команды ping истекло время ожидания.",
            "ping_timeout_action": "Повторите проверку ping или используйте результаты DNS, TCP и HTTPS.",
            "ping_start_title": "Не удалось запустить локальную команду ping",
            "ping_start_why": "Система не смогла запустить локальную утилиту ping; измерений потерь и задержки нет.",
            "ping_start_action": "Используйте результаты DNS, TCP и HTTPS; проверьте локальную утилиту ping отдельно.",
            "ping_encode_title": "Не удалось закодировать аргументы ping",
            "ping_encode_why": "При подготовке команды ping произошла локальная ошибка кодировки. Данные о потере пакетов отсутствуют.",
            "ping_encode_action": "Проверьте имя хоста и локальную кодировку; используйте результаты DNS, TCP и HTTPS.",
            "ping_decode_title": "Не удалось прочитать вывод ping",
            "ping_decode_why": "Не удалось декодировать локальный вывод ping. Данных о потере пакетов нет.",
            "ping_decode_action": "Используйте результаты DNS, TCP и HTTPS; проверьте кодировку терминала.",
            "ping_action": "Это не доказывает отсутствие интернета: некоторые сети блокируют ICMP. Ориентируйтесь также на DNS, TCP и HTTPS.",
            "latency_title": "Высокая задержка Ping",
            "latency_why": "Среднее время ответа составило {avg} мс.",
            "latency_action": "Попробуйте ближайший сервер, остановите большие загрузки или сравните другую сеть."
        },
        "tg": {
            "dns_title": "DNS: суроғаи IP-и сомона ёфт нашуд",
            "dns_why": "DNS барои ин номи сомона суроғаи IP барнагардонд.",
            "dns_action": "Номи сомонаро санҷед, шабакаи дигарро истифода баред ё танзимоти DNS-ро муқоиса кунед.",
            "dns_permission_title": "DNS: иҷозати ҷустуҷӯи маҳаллӣ дода нашуд",
            "dns_permission_why": "Ҳалкунандаи номҳои маҳаллӣ хатои рад шудани иҷозатро хабар дод. Ин набудани сабтҳои DNS ё дастнорасии шабакаро исбот намекунад.",
            "dns_permission_action": "Иҷозатҳои шабакавии дастгоҳро бо масъули он санҷед ва натиҷаҳои ҷудогонаи TCP ва HTTPS-ро бинед. Иҷозатҳои мавҷударо суст накунед.",
            "dns_encoding_title": "DNS: хатои маҳаллии рамзгузории номи мизбон",
            "dns_encoding_why": "Санҷиши маҳаллӣ рамзгузории номи мизбонро коркард карда натавонист. Ин набудани сабтҳои DNS ё дастнорасии шабакаро исбот намекунад.",
            "dns_encoding_action": "Номи мизбон ва рамзгузории матни маҳаллиро санҷед; натиҷаҳои алоҳидаи TCP ва HTTPS-ро бинед.",
            "dns_resolver_failure_title": "DNS: ҳалкунандаи номҳо хато дод",
            "dns_resolver_failure_why": "Ҳалкунандаи номҳои DNS дар бораи хато хабар дод. Ин маънои нодуруст будани номи сомонаро надорад.",
            "dns_temporary_title": "DNS: хатои муваққатӣ ҳангоми ёфтани суроға",
            "dns_temporary_why": "Система ҳангоми ҷустуҷӯи суроғаи IP аз хатои муваққатӣ хабар дод.",
            "dns_retry_action": "Санҷишро такрор кунед. Агар хато такрор шавад, пайвасти шабака ва танзимоти DNS-ро санҷед.",
            "dns_timeout_title": "DNS: муҳлати интизорӣ ба охир расид",
            "dns_timeout_why": "Система хабар дод, ки муҳлати интизорӣ ҳангоми ҷустуҷӯи суроғаи IP ба охир расид.",
            "dns_https_title": "HTTPS ҷавоб дод, гарчанде DNS-и маҳаллӣ ноком шуд",
            "dns_https_why": "Санҷиши DNS-и маҳаллӣ ноком шуд, вале дархости HTTPS ҷавоби HTTP гирифт. Ин санҷишҳо метавонанд бо роҳҳои гуногун гузаранд.",
            "dns_tcp_title": "TCP-порти 443 дастрас буд, бо вуҷуди хатои санҷиши маҳаллии DNS",
            "dns_tcp_why": "Санҷиши ҷудогонаи TCP пайваст шуд, аммо дархости HTTPS муваффақ нашуд. Пайвасти TCP кори HTTPS-ро тасдиқ намекунад.",
            "dns_tcp_action": "Кори хидмати HTTPS-ро санҷед. Агар хатои DNS такрор шавад, танзимоти маҳаллии DNS-ро бинед.",
            "dns_https_action": "Рамзи HTTP-ро бинед. Агар хатои DNS такрор шавад, танзимоти маҳаллии DNS ва проксиро санҷед.",

            "https_resolver_title": "HTTPS хатои ҳалкунии номро хабар дод",
            "https_resolver_why": "Адаптери HTTPS пеш аз гирифтани ҷавоби қобили истифодаи HTTP хатои ҳалкунии номро хабар дод. Хато метавонад ба масири дигари дархост, масалан проксии танзимшуда, тааллуқ дошта бошад; ин набудани сабти DNS-и номи ҷудогона санҷидашударо исбот намекунад.",
            "https_resolver_action": "Натиҷаҳои ҷудогонаи DNS ва TCP ва танзимоти муқаррарии HTTPS ё проксиро бинед. Санҷиши сертификатро хомӯш накунед.",
            "https_tls_title": "HTTPS хатои TLS-ро хабар дод",
            "https_tls_why": "Адаптери HTTPS хатои TLS-ро бе сабти ҷавоби қобили истифодаи HTTP хабар дод. Ин нокомии санҷиши сертификат, қатъи хадамот ё сабаби мушаххасро исбот намекунад.",
            "https_tls_action": "Натиҷаҳои ҷудогонаи DNS ва TCP ва танзимоти муқаррарии хадамот ё проксиро санҷед. Санҷиши сертификатро хомӯш накунед.",
            "https_permission_title": "HTTPS: иҷозати дархости маҳаллӣ дода нашуд",
            "https_permission_why": "Адаптери маҳаллии HTTPS рад шудани иҷозатро хабар дод. Ҷавоби қобили истифодаи HTTP сабт нашуд; ин қатъ шудани хадамот ё мушкили сертификатро исбот намекунад.",
            "https_permission_action": "Иҷозатҳои шабакаро бо масъули дастгоҳ санҷед ва натиҷаҳои ҷудогонаи DNS ва TCP-ро бинед. Иҷозатҳоро суст накунед.",
            "https_protocol_title": "HTTPS ҷавоби қобили истифодаи HTTP нагирифт",
            "https_protocol_why": "Мубодилаи HTTP бе ҷавоби қобили истифода анҷом ёфт. Ин хато қатъ шудани хадамот ё мушкили сертификатро тасдиқ намекунад.",
            "https_protocol_action": "Натиҷаҳои ҷудогонаи DNS ва TCP-ро бинед ва кори хадамот ё проксиро ба таври муқаррарӣ санҷед. Тасдиқи сертификатро хомӯш накунед.",
            "https_encoding_title": "HTTPS хатои рамзгузории матни маҳаллиро хабар дод",
            "https_encoding_why": "Санҷиши маҳаллии HTTPS рамзгузории матнро коркард карда натавонист. Рамзи HTTP сабт нашуд; ин мушкили сервер ё сертификатро тасдиқ намекунад.",
            "https_encoding_action": "Номи хост ва рамзгузории маҳаллиро санҷед. Тасдиқи сертификатро хомӯш накунед; натиҷаҳои ҷудогонаи DNS ва TCP-ро бинед.",
            "https_failed_title": "TCP-порти 443 дастрас буд, аммо дархости HTTPS ноком шуд",
            "https_failed_why": "DNS суроғаи сомонаро ёфт ва санҷиши TCP пайваст шуд, вале дархости HTTPS муваффақ нашуд.",
            "https_failed_action": "Сана ва вақти дастгоҳ, танзимоти проксии HTTPS ва ҳолати хадамотро санҷед.",
            "https_certificate_title": "TCP-порти 443 дастрас буд, аммо тасдиқи сертификати HTTPS ноком шуд",
            "https_certificate_independent_title": "Дархости ҷудогонаи HTTPS хатои тасдиқи сертификатро нишон дод",
            "https_certificate_why": "Дархости HTTPS сертификатро тасдиқ карда натавонист. Танҳо ин хато нишон намедиҳад, ки муҳлати сертификат гузаштааст, номи мизбон номувофиқ аст ё танзимоти эътимод мушкил дорад.",
            "https_certificate_action": "Сана ва вақти дастгоҳ ва сертификати хадамотро санҷед ё ба мудир муроҷиат кунед. Санҷиши сертификатро хомӯш накунед.",
            "https_timeout_title": "TCP-порти 443 дастрас буд, аммо муҳлати интизории дархости HTTPS ба охир расид",
            "https_timeout_independent_title": "Муҳлати интизории дархости ҷудогонаи HTTPS ба охир расид",
            "https_timeout_independent_why": "Муҳлати интизории маҳаллии дархости HTTPS бе ҷавоби қобили истифодаи HTTP ба охир расид. Танҳо ин ҳолат муайян намекунад, ки кадом хадамот ё қисми шабака сабаби таъхир буд.",
            "https_timeout_why": "Санҷиши ҷудогонаи TCP пайваст шуд, аммо муҳлати интизории дархости HTTPS ба охир расид.",
            "https_timeout_action": "Санҷишро такрор кунед. Агар ин ҳолат танҳо барои ҳамин хадамот такрор шавад, вазъи онро санҷед.",
            "tcp_resolver_title": "TCP: пайвасти мустақим хатои ҳалкунии номро хабар дод",
            "tcp_resolver_why": "Адаптери пайвасти мустақими TCP пеш аз барқарор шудани пайваст хатои ҳалкунии номро хабар дод. Ин баста будани порти дур ё нокомии санҷиши ҷудогонаи DNS-ро исбот намекунад.",
            "tcp_resolver_action": "Натиҷаҳои ҷудогонаи DNS ва HTTPS ва танзимоти муқаррарии номи мизбон ё ҳалкунандаи номро санҷед.",
            "tcp_refusal_title": "TCP: пайвасти мустақим рад шуд",
            "tcp_refusal_why": "Адаптери TCP аз рад шудани ин кӯшиши пайвасти мустақим хабар дод. Ин сабаб, ҷузъи радкунанда ё кори роҳи ҷудогонаи HTTPS-ро муайян намекунад.",
            "tcp_refusal_action": "Натиҷаҳои ҷудогонаи DNS ва HTTPS ва танзимоти муқаррарии шабака ё хизматрасониро бинед.",
            "tcp_timeout_title": "TCP: муҳлати пайвасти мустақим гузашт",
            "tcp_timeout_why": "Муҳлати санҷиши мустақими TCP бе барқарор шудани пайваст ба охир расид. Ин рад шудани пайваст аз ҷониби мизбони дур, баста будани порт ё қатъ шудани хадамотро исбот намекунад.",
            "tcp_timeout_action": "Натиҷаҳои ҷудогонаи DNS ва HTTPS ва дар сурати такрори хато танзимоти муқаррарии шабака ё хадамотро санҷед.",
            "tcp_permission_title": "TCP: иҷозати пайвасти маҳаллӣ дода нашуд",
            "tcp_permission_why": "Сокети маҳаллӣ хатои рад шудани иҷозатро баргардонд. Ин кушода ё баста будани порти дурро тасдиқ намекунад.",
            "tcp_permission_action": "Иҷозатҳои шабакавии дастгоҳро бо масъули он санҷед ва натиҷаҳои ҷудогонаи DNS ва HTTPS-ро бинед. Иҷозатҳои мавҷударо суст накунед.",
            "tcp_encoding_title": "TCP: хатои маҳаллии рамзгузории номи мизбон",
            "tcp_encoding_why": "Санҷиши мустақими TCP хатои маҳаллии рамзгузории номи мизбонро хабар дод. Ин баста ё дастнорас будани порти 443-ро исбот намекунад.",
            "tcp_encoding_action": "Номи мизбон ва рамзгузории матни маҳаллиро санҷед; натиҷаҳои алоҳидаи DNS ва HTTPS-ро бинед.",
            "tcp_failed_title": "Пайвастшавӣ ба TCP-порти 443 муваффақ нашуд",
            "tcp_failed_why": "DNS суроғаи сомонаро ёфт, аммо санҷиши TCP пайваст нашуд ва дархости HTTPS ноком шуд.",
            "tcp_failed_action": "Санҷед, ки хадамот кор мекунад ва шабака, сипар ё VPN пайвастшавиро иҷозат медиҳад.",
            "tcp_https_title": "HTTPS ҷавоб дод, аммо санҷиши мустақими TCP ноком шуд",
            "tcp_https_why": "Санҷиши мустақим ба порти TCP 443 пайваст нашуд, вале дархости ҷудогонаи HTTPS ҷавоби HTTP гирифт. Санҷишҳо метавонанд бо роҳҳои гуногун гузаранд.",
            "tcp_https_action": "Рамзи HTTP-ро бинед. Агар барнома ба пайвасти мустақим ниёз дошта бошад, танзимоти шабака ва проксии HTTPS-и онро санҷед.",
            "healthy_title": "Пайвасти бехатар дастрас аст",
            "healthy_why": "NetScope суроғаи сомонаро ёфт ва тавассути HTTPS ҷавоби HTTP гирифт. Ин бехатарии сомона ва пурра бор шудани саҳифаро тасдиқ намекунад.",
            "healthy_action": "Агар барнома ҳанӯз кор накунад, сервер, ҳисоб, прокси ва танзимоти худи барномаро санҷед.",
            "http_title": "Дархости HTTPS ҷавоби HTTP {code} гирифт",
            "http_why": "Рамзи хатои HTTP маънои қатъ будани пайвастро надорад, аммо дархост муваффақ нашуд.",
            "http_redirect_why": "Санҷиш бо ҷавоби равонакунӣ анҷом ёфт; NetScope ҷавоби ниҳоӣ нагирифт.",
            "http_redirect_action": "Суроғаи аввалро дар браузер кушоед ва бинед, ки саҳифаи ниҳоӣ бор мешавад ё не.",
            "http_300_why": "HTTP 300 хабар медиҳад, ки барои манбаъ якчанд интихоб мавҷуд аст. Ин ҷавоб яке аз интихобҳо ё пурра бор шудани саҳифаро тасдиқ намекунад.",
            "http_300_action": "Суроғаи аввалро ба таври муқаррарӣ кушоед ва агар хадамот интихоб пешниҳод кунад, варианти лозимро интихоб кунед.",
            "http_304_why": "HTTP 304 ҷавоби Not Modified («Тағйир наёфтааст») мебошад ва одатан ба дархости шартӣ дода мешавад. Ин рамз муҳтавои захирашуда ё пурра бор шудани саҳифаро тасдиқ намекунад.",
            "http_304_action": "Барои пурра бор кардани саҳифа, суроғаи аввалро ба таври муқаррарӣ кушоед. NetScope танҳо рамзи ҷавобро сабт кард.",
            "http_4xx": "Суроға ва зарурати иҷозат ё ворид шудан ба ҳисобро санҷед.",
            "http_401_why": "Сервер тавассути HTTPS хабар дод, ки дархост барои ин манбаъ аутентификатсияи дуруст надорад. Ин нокомии пайваст нест.",
            "http_401_action": "Хадамотро ба таври муқаррарӣ кушоед ва санҷед, ки ворид шудан ба ҳисоб лозим аст ё не. NetScope кӯшиши ворид шудан накард.",
            "http_403_why": "Сервери HTTPS дархостро фаҳмид, вале иҷрои онро рад кард. Танҳо ҷавоб қоидаи иҷозат ё сабаби радро нишон намедиҳад.",
            "http_403_action": "Санҷед, ки истифодаи ин манбаъ ба шумо иҷозат аст ё ба мудири хадамот муроҷиат кунед.",
            "http_404_why": "Сервер тавассути HTTPS ҷавоб дод, аммо хабар дод, ки саҳифа дар ин суроға ёфт нашуд.",
            "http_404_action": "Суроғаи саҳифаро санҷед ё саҳифаи дигари сомонаро, ки кор мекунад, кушоед.",
            "http_405_why": "Ҷавоби HTTP 405 нишон медиҳад, ки усули дархости гирифташуда барои ин манбаъ иҷозат дода нашудааст. NetScope санҷишро бо HEAD оғоз мекунад, аммо адаптери HTTP пас аз равонакунӣ метавонад усули дигарро истифода барад.",
            "http_405_action": "Суроғаи аввалро дар браузер кушоед ва бинед, ки саҳифа бор мешавад ё не. Ин ташхис пурра бор шудани саҳифаро тасдиқ намекунад.",
            "http_407_why": "Ҷавоби HTTPS хабар медиҳад, ки прокси барои ин дархост аутентификатсияи дуруст талаб мекунад. Ин нишон намедиҳад, ки хадамоти мақсаднок воридшавӣ талаб мекунад.",
            "http_407_action": "Танзимоти проксиро санҷед ё ба мудири он муроҷиат кунед. NetScope кӯшиши аутентификатсия дар проксиро накард.",
            "http_408_why": "Сервер хабар дод, ки дархости пурраро сари вақт нагирифт. NetScope ҷавоби HTTPS гирифт; ин аз анҷоми муҳлати интизории маҳаллии HTTPS фарқ мекунад.",
            "http_408_action": "Баъдтар такрор кунед. Агар ҷавоб такрор шавад, вазъи хадамотро санҷед; танҳо ҷавоб нишон намедиҳад, ки таъхир дар кадом қисми роҳ ба вуҷуд омад.",
            "http_410_why": "Ҷавоби HTTPS хабар медиҳад, ки ин манбаъ дигар дар суроғаи дархостшуда дастрас нест ва эҳтимол ин ҳолат доимӣ аст. Ин маънои онро надорад, ки тамоми сомона дастрас нест.",
            "http_410_action": "Суроғаи ҷориро санҷед ё ба мудири хадамот муроҷиат кунед, ба ҷойи такроран санҷидани суроғаи кӯҳна.",
            "http_429_why": "Сервер хабар дод, ки дар муддати кӯтоҳ дархостҳо аз ҳад зиёд буданд. Ҷавоби HTTPS расид, вале хадамот дархостро маҳдуд кард.",
            "http_429_action": "Пеш аз такрори санҷиш каме интизор шавед. Агар хадамот вақти интизориро нишон диҳад, онро риоя кунед.",
            "http_502_why": "Ҷавоби HTTPS хабар медиҳад, ки дарвоза ё прокси аз сервери болоӣ ҷавоби нодуруст гирифт. Ин нишон намедиҳад, ки кадом ҷузъ ноком шуд ё пайвасти шумо сабаби хато буд.",
            "http_502_action": "Вазъи хадамотро санҷед ва баъдтар такрор кунед. Агар хато такрор шавад, рамзи сабтшудаи HTTP 502-ро ба мудири хадамот хабар диҳед.",
            "http_503_why": "Сомона тавассути HTTPS ҷавоб дод, аммо хабар дод, ки муваққатан дархостро иҷро карда наметавонад.",
            "http_503_action": "Баъдтар такрор кунед. Ҳолати хидматро санҷед ё агар хидмат вақти такрорро гуфта бошад, то он вақт интизор шавед.",
            "http_504_why": "NetScope аз HTTPS ҷавоб гирифт. Хадамот хабар дод, ки дарвоза ё проксии он аз сервери дигар сари вақт ҷавоб нагирифт.",
            "http_504_action": "Вазъи хадамотро санҷед ва баъдтар такрор кунед.",
            "http_5xx": "Баъдтар такрор кунед ё ҳолати хадамотро санҷед.",
            "loss_title": "Ping талафи бастаҳои маълумотро нишон дод",
            "loss_why": "Талафи {loss}% бастаҳо метавонад таъхир ё қатъшавиро ба вуҷуд орад.",
            "loss_action": "Санҷишро такрор кунед, Wi-Fi ва интернети мобилиро муқоиса кунед ва ба роутер наздиктар шавед.",
            "ping_no_replies_title": "Ping хабар дод, ки ҳеҷ ҷавоб нагирифт",
            "ping_no_replies_why": "Натиҷаи ин санҷиши ping талафи 100% бастаҳои маълумотро нишон дод.",
            "ping_measurements_error_title": "Ping бо вуҷуди хато ченакҳоро хабар дод",
            "ping_measurements_error_why": "Фармони маҳаллии ping бо хато анҷом ёфт, аммо хулоса ченакҳои қобили истифода дорад. Ин анҷоми муваффақонаи ping-ро тасдиқ намекунад.",
            "ping_no_measurements_title": "Ченакҳои ping дастрас нестанд",
            "ping_no_measurements_why": "Фармони маҳаллии ping бо рамзи сифр анҷом ёфт, аммо ченаки қобили истифодаи талаф ё вақти ҷавоб пайдо нашуд. Ин маънои набудани талафро надорад.",
            "ping_interrupted_title": "Фармони маҳаллии ping қатъ шуд",
            "ping_windows_interrupted_why": "Windows хабар дод, ки иҷрои фармони маҳаллии ping бо сигнали консол қатъ шуд. Ченакҳо метавонанд танҳо қисми санҷишро фаро гиранд.",
            "ping_interrupted_why": "Раванди маҳаллии ping бо рамзи манфӣ анҷом ёфт, ки дар POSIX қатъшавӣ бо сигналро ифода мекунад. Ченакҳои сабтшуда метавонанд танҳо қисми санҷишро фаро гиранд.",
            "ping_inconclusive_title": "Натиҷаи ping номуайян аст",
            "ping_inconclusive_why": "Фармони ping бо хато анҷом ёфт ва хулосаи талафи бастаҳоро надод.",
            "ping_inconclusive_action": "Натиҷаи сабтшудаи ping-ро бинед. Барои арзёбии пайваст аз натиҷаҳои DNS, TCP ва HTTPS истифода баред.",
            "ping_title": "Ping дастнорас аст ё баста шудааст",
            "ping_why": "Фармони ping ҷавоб нагирифт.",
            "ping_missing_title": "Фармони ping ёфт нашуд",
            "ping_permission_title": "Дастгоҳ ба иҷрои ping иҷозат надод",
            "ping_timeout_title": "Муҳлати иҷрои фармони ping ба охир расид",
            "ping_missing_why": "Фармони маҳаллии ping ёфт нашуд.",
            "ping_missing_action": "Натиҷаҳои DNS, TCP ва HTTPS-ро бинед. Барои санҷиши ҷудогона бубинед, ки барномаи ping насб шудааст ё не.",
            "ping_permission_why": "Система ба иҷрои фармони маҳаллии ping иҷозат надод.",
            "ping_permission_action": "Натиҷаҳои DNS, TCP ва HTTPS-ро бинед. Агар ping лозим бошад, аз мудири дастгоҳ пурсед, ки истифодаи он иҷозат аст ё не.",
            "ping_timeout_why": "Муҳлати интизории фармони ping ба охир расид.",
            "ping_timeout_action": "Санҷиши ping-ро такрор кунед ё натиҷаҳои DNS, TCP ва HTTPS-ро бинед.",
            "ping_start_title": "Фармони маҳаллии ping оғоз нашуд",
            "ping_start_why": "Система барномаи маҳаллии ping-ро оғоз карда натавонист; ченаки талаф ва таъхир дастрас нест.",
            "ping_start_action": "Натиҷаҳои DNS, TCP ва HTTPS-ро бинед; барномаи маҳаллии ping-ро ҷудогона санҷед.",
            "ping_encode_title": "Рамзгузории аргументҳои ping ноком шуд",
            "ping_encode_why": "Ҳангоми омода кардани фармони ping хатои маҳаллии рамзгузорӣ рух дод. Андозагирии талафи бастаҳо дастрас нест.",
            "ping_encode_action": "Номи хост ва рамзгузории маҳаллиро санҷед; натиҷаҳои DNS, TCP ва HTTPS-ро истифода баред.",
            "ping_decode_title": "Натиҷаи ping хонда нашуд",
            "ping_decode_why": "Рамзгузории натиҷаи маҳаллии ping хонда нашуд. Ченаки талафи бастаҳо дастрас нест.",
            "ping_decode_action": "Натиҷаҳои DNS, TCP ва HTTPS-ро бинед; рамзгузории терминалро санҷед.",
            "ping_action": "Ин танҳо маънои қатъ будани интернетро надорад: баъзе шабакаҳо ICMP-ро мебанданд. Натиҷаҳои DNS, TCP ва HTTPS-ро низ бинед.",
            "latency_title": "Таъхири Ping баланд аст",
            "latency_why": "Вақти миёнаи ҷавоб {avg} мс буд.",
            "latency_action": "Сервери наздиктарро санҷед, боргирии калонро боздоред ё шабакаи дигарро муқоиса кунед."
        }
    }[lang]

    if not dns.get("ok"):
        status = "limited" if https.get("ok") else "problem"
        if https.get("ok"):
            findings.append({
                "title": messages["dns_https_title"],
                "why": messages["dns_https_why"],
                "action": messages["dns_https_action"],
            })
        elif tcp.get("open") is True:
            findings.append({
                "title": messages["dns_tcp_title"],
                "why": messages["dns_tcp_why"],
                "action": messages["dns_tcp_action"],
            })
        reason = dns_reason or "dns"
        findings.append({
            "title": messages[f"{reason}_title"],
            "why": messages[f"{reason}_why"],
            "action": messages[f"{reason}_action" if reason in ("dns_encoding", "dns_permission")
                               else "dns_retry_action" if dns_reason else "dns_action"]
        })
    elif not https.get("ok"):
        status = "limited"
        if not tcp.get("open"):
            reason = "tcp_failed"
        else:
            reason = ("https_encoding" if https_encoding_failed else
                      "https_permission" if https_permission_failed else
                      "https_protocol" if https_protocol_failed else
                      "https_certificate" if https_certificate_failed else
                      "https_tls" if https_tls_failed else
                      "https_resolver" if https_resolver_failed else
                      "https_timeout" if https_timed_out else "https_failed")
        findings.append({
            "title": messages[f"{reason}_title"],
            "why": messages[f"{reason}_why"],
            "action": messages[f"{reason}_action"]
        })
    else:
        status = "healthy"
        # A response does not imply that the separate direct TCP check worked.
        reason = "tcp_https" if tcp.get("open") is False else "healthy"
        findings.append({
            "title": messages[f"{reason}_title"],
            "why": messages[f"{reason}_why"],
            "action": messages[f"{reason}_action"]
        })

    # Retain the independent local encoding outcome when DNS or TCP guided
    # the primary explanation. Do not replace or infer their measurements.
    if https_encoding_failed and not (dns.get("ok") and tcp.get("open")):
        findings.append({key: messages[f"https_encoding_{key}"] for key in ("title", "why", "action")})

    if https_permission_failed and not (dns.get("ok") and tcp.get("open")):
        findings.append({key: messages[f"https_permission_{key}"] for key in ("title", "why", "action")})

    if https_protocol_failed and not (dns.get("ok") and tcp.get("open")):
        findings.append({key: messages[f"https_protocol_{key}"] for key in ("title", "why", "action")})

    if https_resolver_failed and not (dns.get("ok") and tcp.get("open")):
        findings.append({key: messages[f"https_resolver_{key}"] for key in ("title", "why", "action")})

    if https_tls_failed and not (dns.get("ok") and tcp.get("open")):
        findings.append({key: messages[f"https_tls_{key}"] for key in ("title", "why", "action")})

    # DNS and the direct TCP check can fail while the separate HTTPS
    # adapter reports certificate verification failure. Retain the typed
    # evidence without claiming that the direct TCP check connected.
    if https_certificate_failed and not (dns.get("ok") and tcp.get("open")):
        findings.append({
            "title": messages["https_certificate_independent_title"],
            "why": messages["https_certificate_why"],
            "action": messages["https_certificate_action"],
        })

    # A local timeout from the separate HTTPS request is still useful
    # when the independent DNS or TCP check failed. Do not infer that the
    # direct TCP check succeeded or a remote service caused the delay.
    if https_timed_out and not (dns.get("ok") and tcp.get("open")):
        findings.append({
            "title": messages["https_timeout_independent_title"],
            "why": messages["https_timeout_independent_why"],
            "action": messages["https_timeout_action"],
        })

    # Explain recorded direct TCP diagnostics independently of the
    # DNS/HTTPS outcomes. Do not reinterpret a measured result or retry it.
    if tcp.get("open") is False:
        local_reason = {
            "TCP connection could not process the hostname encoding": "tcp_encoding",
            "TCP connection access was denied locally": "tcp_permission",
            "TCP connection timed out": "tcp_timeout",
            "TCP connection reported a refusal": "tcp_refusal",
            "TCP connection reported a name-resolution error": "tcp_resolver",
        }.get(tcp.get("error"))
        if local_reason:
            findings.append({key: messages[f"{local_reason}_{key}"] for key in ("title", "why", "action")})

    # Interpret the reported response only; do not change redirect handling.
    code = https.get("status_code")
    if code in (300, 304):
        findings.append({
            "title": messages["http_title"].format(code=code),
            "why": messages[f"http_{code}_why"],
            "action": messages[f"http_{code}_action"],
        })
    elif code in (301, 302, 303, 307, 308):
        findings.append({
            "title": messages["http_title"].format(code=code),
            "why": messages["http_redirect_why"],
            "action": messages["http_redirect_action"],
        })
    elif isinstance(code, int) and 400 <= code < 600:
        if code == 401:
            why, action = "http_401_why", "http_401_action"
        elif code == 403:
            why, action = "http_403_why", "http_403_action"
        elif code == 404:
            why, action = "http_404_why", "http_404_action"
        elif code == 405:
            # The check starts with HEAD; a redirect may change the method.
            # A 405 does not establish whether a complete page loads.
            why, action = "http_405_why", "http_405_action"
        elif code == 407:
            why, action = "http_407_why", "http_407_action"
        elif code == 408:
            why, action = "http_408_why", "http_408_action"
        elif code == 410:
            why, action = "http_410_why", "http_410_action"
        elif code == 429:
            why, action = "http_429_why", "http_429_action"
        elif code == 502:
            why, action = "http_502_why", "http_502_action"
        elif code == 503:
            why, action = "http_503_why", "http_503_action"
        elif code == 504:
            why, action = "http_504_why", "http_504_action"
        else:
            why = "http_why"
            action = "http_4xx" if code < 500 else "http_5xx"
        findings.append({
            "title": messages["http_title"].format(code=code),
            "why": messages[why],
            "action": messages[action],
        })

    stats = ping.get("statistics", {})
    loss = stats.get("packet_loss_percent")
    avg = stats.get("avg_ms")
    # subprocess uses a negative return code for signal termination on POSIX.
    # Retain any recorded measurements but distinguish an interrupted command.
    code = ping.get("returncode")
    interrupted = cli._native_interrupted(code, cli.platform.system() == "Windows")
    if interrupted:
        findings.append({
            "title": messages["ping_interrupted_title"],
            "why": messages["ping_interrupted_why" if code < 0 else "ping_windows_interrupted_why"],
            "action": messages["ping_inconclusive_action"],
        })
    # A partial-loss summary proves some replies even if the command failed.
    partial_reply = loss is not None and 0 < loss < 100
    # A measured no-reply result is different from an unavailable command.
    # Use the summary even when the platform's command reports a zero exit.
    if loss == 100:
        findings.append({
            "title": messages["ping_no_replies_title"],
            "why": messages["ping_no_replies_why"],
            "action": messages["ping_action"],
        })
    elif ping.get("ok") is True and type(ping.get("returncode")) is int and ping["returncode"] == 0 and not stats:
        findings.append({
            "title": messages["ping_no_measurements_title"],
            "why": messages["ping_no_measurements_why"],
            "action": messages["ping_inconclusive_action"],
        })
    elif ping.get("ok") or partial_reply or loss == 0 or avg is not None:
        # A nonzero exit does not invalidate a recorded timing or zero-loss
        # summary. Keep the command failure distinct from network evidence.
        if not ping.get("ok") and not partial_reply and not interrupted:
            findings.append({
                "title": messages["ping_measurements_error_title"],
                "why": messages["ping_measurements_error_why"],
                "action": messages["ping_inconclusive_action"],
            })
        if loss is not None and loss > 0:
            findings.append({
                "title": messages["loss_title"],
                "why": messages["loss_why"].format(loss=loss),
                "action": messages["loss_action"]
            })
        if avg is not None and avg > 150:
            findings.append({
                "title": messages["latency_title"],
                "why": messages["latency_why"].format(avg=avg),
                "action": messages["latency_action"]
            })
    elif interrupted:
        # The interruption finding above already explains absent measurements.
        pass
    elif not stats and ping.get("returncode"):
        # A command error without usable statistics does not establish packet loss.
        findings.append({
            "title": messages["ping_inconclusive_title"],
            "why": messages["ping_inconclusive_why"],
            "action": messages["ping_inconclusive_action"],
        })
    else:
        error = ping.get("error")
        localized = {
            "ping command not found": "ping_missing",
            "ping command permission denied": "ping_permission",
            "ping command timed out": "ping_timeout",
            "ping command arguments could not be encoded": "ping_encode",
            "ping command output could not be decoded": "ping_decode",
            "ping command could not be started": "ping_start",
        }.get(error)
        why = messages[f"{localized}_why"] if localized else ping.get("error", messages["ping_why"])
        action = messages[f"{localized}_action"] if localized else messages["ping_action"]
        title = messages[f"{localized}_title"] if localized else messages["ping_title"]
        findings.append({"title": title, "why": why, "action": action})

    return {
        "tool": "NetScope",
        "version": cli.VERSION,
        "host": host,
        "status": status,
        "duration_ms": round((time.perf_counter() - started) * 1000, 2),
        "checks": checks,
        "findings": findings,
        "privacy": "Results are generated locally and are not uploaded by NetScope."
    }
