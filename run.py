"""Run the local MathLink demo from the project root."""
import asyncio
from setup_models import prepare

if __name__ == '__main__':
    prepare()
    from desktop.dashboard import serve
    try:
        asyncio.run(serve())
    except KeyboardInterrupt:
        pass
