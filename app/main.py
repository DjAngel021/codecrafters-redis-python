from app.server.redis_server import RedisServer


def main():
    redis = RedisServer()
    redis.start()


if __name__ == "__main__":
    main()