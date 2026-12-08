import transport as domain
import connector


def start_backend():
    global origin
    origin = connector.start()


def submit(db, actor, data):
    host, context = domain.context(data["service"])
    return {
        "service": host,
        "negotiated": connector.negotiate(context, host, origin.server_port),
        "verify_hostname": context.check_hostname,
        "minimum": context.minimum_version.name,
    }, {}
