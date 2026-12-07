"""
    ferrigments.__main__
    ~~~~~~~~~~~~~~~~~

    Main entry point for ``python -m ferrigments``.

    :copyright: Copyright 2006-present by the Pygments team, see AUTHORS.
    :license: BSD, see LICENSE for details.
"""

import sys
import ferrigments.cmdline

try:
    sys.exit(ferrigments.cmdline.main(sys.argv))
except KeyboardInterrupt:
    sys.exit(1)
