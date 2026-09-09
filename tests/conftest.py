"""Load the dependency-light API without importing Home Assistant."""

import sys
import types
from pathlib import Path

package = types.ModuleType("yuhang_water")
package.__path__ = [str(Path(__file__).parents[1] / "custom_components/yuhang_water")]
sys.modules["yuhang_water"] = package
