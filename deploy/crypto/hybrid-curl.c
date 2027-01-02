/* SPDX-License-Identifier: LicenseRef-Confluxor-Public-1.1 */
#if defined(_WIN32)
#include <winsock2.h>
#else
#include <fcntl.h>
#include <sys/socket.h>
#include <unistd.h>
#endif
#include <curl/curl.h>
#include <openssl/ssl.h>
#include <openssl/pem.h>
#include <openssl/x509.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#if defined(_WIN32)
#define EXPORT __declspec(dllexport)
#else
#define EXPORT __attribute__((visibility("default")))
#endif

typedef int (*receive_fn)(const void *, size_t, int);
typedef int (*cancel_fn)(void);

struct transfer {
    CURL *easy;
    const unsigned char *pin;
    receive_fn receive;
    cancel_fn cancel;
    int admitted;
};

EXPORT int ox_curl_initialize(void)
{
    const curl_version_info_data *version = curl_version_info(CURLVERSION_NOW);
    if (!version || version->version_num != 0x081800 || !version->ssl_version ||
        strcmp(version->ssl_version, "OpenSSL/4.1.1"))
        return 0;
    /* Compare the loaded OpenSSL library as well as curl's reported backend. */
    return OpenSSL_version_num() == 0x40100010L &&
        (version->features & CURL_VERSION_ASYNCHDNS) &&
        curl_global_init(CURL_GLOBAL_DEFAULT) == CURLE_OK;
}

static int before_request(void *state, char *peer, char *local, int port, int local_port)
{
    (void)peer;
    (void)local;
    (void)port;
    (void)local_port;
    struct transfer *transfer = state;
    struct curl_tlssessioninfo *session = NULL;
    if (transfer->admitted || transfer->cancel() ||
        curl_easy_getinfo(transfer->easy, CURLINFO_TLS_SSL_PTR, &session) != CURLE_OK ||
        !session || session->backend != CURLSSLBACKEND_OPENSSL || !session->internals)
        return CURL_PREREQFUNC_ABORT;
    SSL *ssl = session->internals;
    const char *group = SSL_group_to_name(ssl, SSL_get_negotiated_group(ssl));
    if (SSL_version(ssl) != TLS1_3_VERSION || SSL_session_reused(ssl) ||
        SSL_get_verify_result(ssl) != X509_V_OK || !group || strcmp(group, "X25519MLKEM768"))
        return CURL_PREREQFUNC_ABORT;
    if (transfer->pin) {
        unsigned char observed[EVP_MAX_MD_SIZE];
        unsigned int length = 0;
        X509 *leaf = SSL_get0_peer_certificate(ssl);
        if (!leaf || !X509_digest(leaf, EVP_sha256(), observed, &length) || length != 32 ||
            CRYPTO_memcmp(observed, transfer->pin, 32))
            return CURL_PREREQFUNC_ABORT;
    }
    transfer->admitted = 1;
    return CURL_PREREQFUNC_OK;
}

static size_t receive_body(char *bytes, size_t size, size_t count, void *state)
{
    struct transfer *transfer = state;
    size_t length = size * count;
    return transfer->admitted && transfer->receive(bytes, length, 0) ? length : 0;
}

static size_t receive_header(char *bytes, size_t size, size_t count, void *state)
{
    struct transfer *transfer = state;
    size_t length = size * count;
    return transfer->admitted && transfer->receive(bytes, length, 1) ? length : 0;
}

static int check_cancel(void *state, curl_off_t a, curl_off_t b, curl_off_t c, curl_off_t d)
{
    (void)a;
    (void)b;
    (void)c;
    (void)d;
    struct transfer *transfer = state;
    return transfer->cancel();
}

/* Whole-transfer bounds. Earlier exports keep the fixed 300 s bound. Version 2 of the revocation transfer
 * takes the caller's bound, which must be at least 1 s and at most 900 s. */
#define FIXED_TRANSFER_MS 300000L
#define MAXIMUM_TRANSFER_SECONDS 900

/* Our own copy of a socket that the caller connected before the transfer. The address is only a stand-in from the range reserved for
 * documentation (RFC 5737): it keeps libcurl from looking the name up, and nothing ever connects to it. */
#define CONNECTED_ORIGIN "https://api.openai.com/"
#define CONNECTED_ADDRESS "api.openai.com:443:192.0.2.1"

struct connected_socket {
    curl_socket_t socket;
    int handed_over;
};

/* libcurl closes a socket that it received here. Its number may then belong to another file, so it is given only once. */
static curl_socket_t hand_over_socket(void *state, curlsocktype purpose, struct curl_sockaddr *address)
{
    (void)address;
    struct connected_socket *connected = state;
    if (purpose != CURLSOCKTYPE_IPCXN || connected->handed_over)
        return CURL_SOCKET_BAD;
    connected->handed_over = 1;
    return connected->socket;
}

static int already_connected(void *state, curl_socket_t socket, curlsocktype purpose)
{
    (void)state;
    (void)socket;
    (void)purpose;
    return CURL_SOCKOPT_ALREADY_CONNECTED;
}

struct revocation_bundle {
    const unsigned char *pem;
    int length;
};

static int no_pem_password(char *buffer, int size, int writing, void *data)
{
    (void)buffer;
    (void)size;
    (void)writing;
    (void)data;
    return 0;
}

static CURLcode require_revocation(CURL *easy, void *context, void *data)
{
    (void)easy;
    const struct revocation_bundle *bundle = data;
    SSL_CTX *ssl = context;
    X509_STORE *store = SSL_CTX_get_cert_store(ssl);
    BIO *input = BIO_new_mem_buf(bundle->pem, bundle->length);
    if (!input)
        return CURLE_OUT_OF_MEMORY;
    STACK_OF(X509_INFO) *objects = PEM_X509_INFO_read_bio(input, NULL, no_pem_password, NULL);
    BIO_free(input);
    int count = objects ? sk_X509_INFO_num(objects) : 0;
    int loaded = count > 0 && count <= 64 && store != NULL;
    for (int i = 0; loaded && i < count; ++i) {
        X509_INFO *info = sk_X509_INFO_value(objects, i);
        loaded = info && !info->x509 && !info->x_pkey && info->crl &&
            X509_STORE_add_crl(store, info->crl) == 1;
    }
    sk_X509_INFO_pop_free(objects, X509_INFO_free);
    if (!loaded || X509_STORE_set_flags(store, X509_V_FLAG_CRL_CHECK | X509_V_FLAG_CRL_CHECK_ALL) != 1)
        return CURLE_SSL_CRL_BADFILE;
    return CURLE_OK;
}

/* The managed caller bounds all buffers. The easy handle owns exactly one transfer. */
static int transfer_request(const char *url, const char *method, char *headers,
    const unsigned char *body, int body_length, const unsigned char *root, int root_length,
    const unsigned char *pin, const struct revocation_bundle *revocation, long transfer_ms,
    struct connected_socket *connected, receive_fn receive, cancel_fn cancel, int *status)
{
    if (getenv("SSLKEYLOGFILE"))
        return CURLE_SSL_CONNECT_ERROR;
    CURL *easy = curl_easy_init();
    if (!easy)
        return CURLE_FAILED_INIT;
    struct transfer transfer = { easy, pin, receive, cancel, 0 };
    struct curl_blob ca = { (void *)root, (size_t)root_length, CURL_BLOB_NOCOPY };
    struct curl_slist *list = NULL;
    struct curl_slist *address = NULL;
    CURLcode result;
    char *line = headers;
    while (*line) {
        char *end = strchr(line, '\n');
        if (!end) {
            result = CURLE_BAD_FUNCTION_ARGUMENT;
            goto done;
        }
        *end = '\0';
        struct curl_slist *next = curl_slist_append(list, line);
        if (!next) {
            result = CURLE_OUT_OF_MEMORY;
            goto done;
        }
        list = next;
        line = end + 1;
    }
#define SET(option, value) do { result = curl_easy_setopt(easy, option, value); if (result) goto done; } while (0)
    SET(CURLOPT_URL, url);
    SET(CURLOPT_PROTOCOLS_STR, "https");
    SET(CURLOPT_HTTP_VERSION, CURL_HTTP_VERSION_1_1);
    SET(CURLOPT_SSLVERSION, CURL_SSLVERSION_TLSv1_3 | CURL_SSLVERSION_MAX_TLSv1_3);
    SET(CURLOPT_SSL_EC_CURVES, "X25519MLKEM768");
    SET(CURLOPT_SSL_VERIFYPEER, 1L);
    SET(CURLOPT_SSL_VERIFYHOST, 2L);
    if (root_length)
        SET(CURLOPT_CAINFO_BLOB, &ca);
    if (revocation) {
        SET(CURLOPT_SSL_CTX_FUNCTION, require_revocation);
        SET(CURLOPT_SSL_CTX_DATA, (void *)revocation);
    }
    if (connected) {
        address = curl_slist_append(NULL, CONNECTED_ADDRESS);
        if (!address) {
            result = CURLE_OUT_OF_MEMORY;
            goto done;
        }
        SET(CURLOPT_RESOLVE, address);
        SET(CURLOPT_OPENSOCKETFUNCTION, hand_over_socket);
        SET(CURLOPT_OPENSOCKETDATA, connected);
        SET(CURLOPT_SOCKOPTFUNCTION, already_connected);
    }
    SET(CURLOPT_SSL_SESSIONID_CACHE, 0L);
    SET(CURLOPT_FRESH_CONNECT, 1L);
    SET(CURLOPT_FORBID_REUSE, 1L);
    SET(CURLOPT_FOLLOWLOCATION, 0L);
    SET(CURLOPT_PROXY, "");
    SET(CURLOPT_HTTP_CONTENT_DECODING, 0L);
    SET(CURLOPT_PATH_AS_IS, 1L);
    SET(CURLOPT_NETRC, CURL_NETRC_IGNORED);
    SET(CURLOPT_NOSIGNAL, 1L);
    SET(CURLOPT_CONNECTTIMEOUT_MS, 5000L);
    SET(CURLOPT_TIMEOUT_MS, transfer_ms);
    SET(CURLOPT_HTTPHEADER, list);
    if (body_length >= 0) {
        SET(CURLOPT_POSTFIELDS, body_length ? (const char *)body : "");
        SET(CURLOPT_POSTFIELDSIZE_LARGE, (curl_off_t)body_length);
    }
    SET(CURLOPT_CUSTOMREQUEST, method);
    SET(CURLOPT_PREREQFUNCTION, before_request);
    SET(CURLOPT_PREREQDATA, &transfer);
    SET(CURLOPT_WRITEFUNCTION, receive_body);
    SET(CURLOPT_WRITEDATA, &transfer);
    SET(CURLOPT_HEADERFUNCTION, receive_header);
    SET(CURLOPT_HEADERDATA, &transfer);
    SET(CURLOPT_NOPROGRESS, 0L);
    SET(CURLOPT_XFERINFOFUNCTION, check_cancel);
    SET(CURLOPT_XFERINFODATA, &transfer);
    result = curl_easy_perform(easy);
    if (!result) {
        long code = 0;
        result = curl_easy_getinfo(easy, CURLINFO_RESPONSE_CODE, &code);
        if (!transfer.admitted || code < 200 || code > 599)
            result = CURLE_WEIRD_SERVER_REPLY;
        if (!result)
            *status = (int)code;
    }
done:
    curl_easy_cleanup(easy);
    curl_slist_free_all(list);
    curl_slist_free_all(address);
    return result;
}
#undef SET

EXPORT int ox_curl_transfer(const char *url, const char *method, char *headers,
    const unsigned char *body, int body_length, const unsigned char *root, int root_length,
    const unsigned char *pin, receive_fn receive, cancel_fn cancel, int *status)
{
    return transfer_request(url, method, headers, body, body_length, root, root_length, pin,
        NULL, FIXED_TRANSFER_MS, NULL, receive, cancel, status);
}

EXPORT int ox_curl_transfer_revocation_v1(const char *url, const char *method, char *headers,
    const unsigned char *body, int body_length, const unsigned char *root, int root_length,
    const unsigned char *pin, const unsigned char *crls, int crl_length,
    receive_fn receive, cancel_fn cancel, int *status)
{
    if (!root || root_length <= 0 || !crls || crl_length <= 0 || crl_length > 8 * 1024 * 1024)
        return CURLE_SSL_CRL_BADFILE;
    struct revocation_bundle bundle = { crls, crl_length };
    return transfer_request(url, method, headers, body, body_length, root, root_length, pin,
        &bundle, FIXED_TRANSFER_MS, NULL, receive, cancel, status);
}

/* The version 1 revocation transfer with an explicit whole-transfer bound in seconds. The bound is
 * required, and a value outside 1..900 s is refused before any connection. */
EXPORT int ox_curl_transfer_revocation_v2(const char *url, const char *method, char *headers,
    const unsigned char *body, int body_length, const unsigned char *root, int root_length,
    const unsigned char *pin, const unsigned char *crls, int crl_length, int transfer_seconds,
    receive_fn receive, cancel_fn cancel, int *status)
{
    if (transfer_seconds < 1 || transfer_seconds > MAXIMUM_TRANSFER_SECONDS)
        return CURLE_BAD_FUNCTION_ARGUMENT;
    if (!root || root_length <= 0 || !crls || crl_length <= 0 || crl_length > 8 * 1024 * 1024)
        return CURLE_SSL_CRL_BADFILE;
    struct revocation_bundle bundle = { crls, crl_length };
    return transfer_request(url, method, headers, body, body_length, root, root_length, pin,
        &bundle, (long)transfer_seconds * 1000L, NULL, receive, cancel, status);
}

#if !defined(_WIN32)
static CURLcode check_connected(int socket)
{
    int type = 0;
    socklen_t length = sizeof(type);
    struct sockaddr_storage address;
    if (socket < 0 || getsockopt(socket, SOL_SOCKET, SO_TYPE, &type, &length) || type != SOCK_STREAM)
        return CURLE_BAD_FUNCTION_ARGUMENT;
    length = sizeof(address);
    if (getsockname(socket, (struct sockaddr *)&address, &length) || address.ss_family != AF_UNIX)
        return CURLE_BAD_FUNCTION_ARGUMENT;
    length = sizeof(address);
    if (getpeername(socket, (struct sockaddr *)&address, &length))
        return CURLE_COULDNT_CONNECT;
    return CURLE_OK;
}

/* The version 2 revocation transfer over a private Unix stream socket that the caller has already connected. The TLS and
 * certificate rules are the same. The destination name is fixed, no name is looked up and no other connection is opened.
 *
 * The caller keeps its socket and closes it afterwards as usual. This function works on its own copy, which programs
 * started meanwhile cannot inherit, and closes that copy before it returns. Whatever the result, it also ends the
 * connection itself, so the other side sees the end without waiting for the caller. A number that is not a connected
 * private stream socket is refused and left alone. */
EXPORT int ox_curl_transfer_connected_v1(int socket, const char *url, const char *method, char *headers,
    const unsigned char *body, int body_length, const unsigned char *root, int root_length,
    const unsigned char *pin, const unsigned char *crls, int crl_length, int transfer_seconds,
    receive_fn receive, cancel_fn cancel, int *status)
{
    int result = check_connected(socket);
    if (result != CURLE_OK)
        return result;
    struct connected_socket connected = { CURL_SOCKET_BAD, 0 };
    struct revocation_bundle bundle = { crls, crl_length };
    /* Without a body, body_length is negative. libcurl would read a missing body from standard input. */
    if (!url || strncmp(url, CONNECTED_ORIGIN, sizeof(CONNECTED_ORIGIN) - 1) || !method || !headers ||
        (!body && body_length > 0) || !receive || !cancel || !status ||
        transfer_seconds < 1 || transfer_seconds > MAXIMUM_TRANSFER_SECONDS)
        result = CURLE_BAD_FUNCTION_ARGUMENT;
    else if (!root || root_length <= 0 || !crls || crl_length <= 0 || crl_length > 8 * 1024 * 1024)
        result = CURLE_SSL_CRL_BADFILE;
    else if ((connected.socket = fcntl(socket, F_DUPFD_CLOEXEC, 0)) < 0)
        result = CURLE_COULDNT_CONNECT;
    else
        result = transfer_request(url, method, headers, body, body_length, root, root_length, pin,
            &bundle, (long)transfer_seconds * 1000L, &connected, receive, cancel, status);
    if (connected.socket >= 0 && !connected.handed_over)
        close(connected.socket);
    shutdown(socket, SHUT_RDWR);
    return result;
}
#endif

/* Separate ABI for a guarded, bodyless connector request. The caller owns
 * HTTP framing and retains this exact authenticated connection until close. */
EXPORT void *ox_curl_source_open_v1(const char *url, const unsigned char *root, int root_length,
    const char *connect_to, cancel_fn cancel)
{
    if (!url || !cancel || root_length < 0 || getenv("SSLKEYLOGFILE"))
        return NULL;
    CURL *easy = curl_easy_init();
    if (!easy)
        return NULL;
    struct transfer transfer = { easy, NULL, NULL, cancel, 0 };
    struct curl_blob ca = { (void *)root, (size_t)root_length, CURL_BLOB_COPY };
    struct curl_slist *destination = NULL;
    curl_socket_t socket = CURL_SOCKET_BAD;
    if (connect_to) {
        destination = curl_slist_append(NULL, connect_to);
        if (!destination)
            goto failed;
    }

#define SET(option, value) do { if (curl_easy_setopt(easy, option, value)) goto failed; } while (0)
    SET(CURLOPT_URL, url);
    SET(CURLOPT_PROTOCOLS_STR, "https");
    SET(CURLOPT_HTTP_VERSION, CURL_HTTP_VERSION_1_1);
    SET(CURLOPT_CONNECT_ONLY, 1L);
    SET(CURLOPT_SSLVERSION, CURL_SSLVERSION_TLSv1_3 | CURL_SSLVERSION_MAX_TLSv1_3);
    SET(CURLOPT_SSL_EC_CURVES, "X25519MLKEM768");
    SET(CURLOPT_SSL_VERIFYPEER, 1L);
    SET(CURLOPT_SSL_VERIFYHOST, 2L);
    if (root_length)
        SET(CURLOPT_CAINFO_BLOB, &ca);
    SET(CURLOPT_SSL_SESSIONID_CACHE, 0L);
    SET(CURLOPT_FRESH_CONNECT, 1L);
    SET(CURLOPT_FOLLOWLOCATION, 0L);
    SET(CURLOPT_PROXY, "");
    SET(CURLOPT_NETRC, CURL_NETRC_IGNORED);
    SET(CURLOPT_NOSIGNAL, 1L);
    SET(CURLOPT_CONNECTTIMEOUT_MS, 5000L);
    SET(CURLOPT_TIMEOUT_MS, 5000L);
    if (destination)
        SET(CURLOPT_CONNECT_TO, destination);
    SET(CURLOPT_PREREQFUNCTION, before_request);
    SET(CURLOPT_PREREQDATA, &transfer);
    SET(CURLOPT_NOPROGRESS, 0L);
    SET(CURLOPT_XFERINFOFUNCTION, check_cancel);
    SET(CURLOPT_XFERINFODATA, &transfer);
    if (curl_easy_perform(easy) || !transfer.admitted || cancel() ||
        curl_easy_getinfo(easy, CURLINFO_ACTIVESOCKET, &socket) || socket == CURL_SOCKET_BAD)
        goto failed;

    /* No managed callbacks or temporary buffers survive connection setup. */
    SET(CURLOPT_CONNECT_TO, NULL);
    SET(CURLOPT_NOPROGRESS, 1L);
    SET(CURLOPT_XFERINFOFUNCTION, NULL);
    SET(CURLOPT_XFERINFODATA, NULL);
    SET(CURLOPT_PREREQFUNCTION, NULL);
    SET(CURLOPT_PREREQDATA, NULL);
#undef SET
    curl_slist_free_all(destination);
    return easy;

failed:
    curl_easy_cleanup(easy);
    curl_slist_free_all(destination);
    return NULL;
}

static void abort_source_socket(CURL *easy)
{
    curl_socket_t socket = CURL_SOCKET_BAD;
    if (curl_easy_getinfo(easy, CURLINFO_ACTIVESOCKET, &socket) == CURLE_OK && socket != CURL_SOCKET_BAD) {
#if defined(_WIN32)
        shutdown(socket, SD_BOTH);
#else
        shutdown(socket, SHUT_RDWR);
#endif
    }
}

EXPORT int ox_curl_source_send_v1(void *handle, const unsigned char *bytes, int length)
{
    size_t count = 0;
    if (!handle || !bytes || length <= 0 || length > 128 * 1024)
        return -1;
    CURLcode result = curl_easy_send(handle, bytes, (size_t)length, &count);
    if (result == CURLE_OK && count == (size_t)length)
        return length;
    /* Stop the physical socket before the caller releases custody. Cleanup
     * cannot flush a partially buffered TLS record after a terminal send. */
    abort_source_socket(handle);
    return -1;
}

EXPORT int ox_curl_source_receive_v1(void *handle, unsigned char *bytes, int length)
{
    size_t count = 0;
    if (!handle || !bytes || length <= 0 || length > 16 * 1024)
        return -1;
    CURLcode result = curl_easy_recv(handle, bytes, (size_t)length, &count);
    return result == CURLE_OK ? (int)count : result == CURLE_AGAIN ? -2 : -1;
}

EXPORT void ox_curl_source_close_v1(void *handle)
{
    if (handle)
        abort_source_socket(handle);
    curl_easy_cleanup(handle);
}
