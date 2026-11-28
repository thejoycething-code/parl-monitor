"""CitizenGO Parliamentary Monitor."""


# LIBYAML FOR EVERY LOAD (28 November 2026, Chris: "Do all 5" of the deploy
# speed-ups). The pure-Python PyYAML parser was 45 of make_country_tracker's
# 200 seconds (277 loads of the config and edition files). yaml.safe_load is
# the C parser's when PyYAML was built with it (the Mini's is), the same
# safe constructors either way; without libyaml nothing changes.
def _fast_yaml():
    try:
        import yaml
    except ImportError:                                     # pragma: no cover
        return
    if getattr(yaml.safe_load, "_pm_libyaml", False) or not hasattr(yaml, "CSafeLoader"):
        return

    def safe_load(stream, _load=yaml.load, _loader=yaml.CSafeLoader):
        return _load(stream, Loader=_loader)
    safe_load._pm_libyaml = True
    safe_load.__doc__ = yaml.safe_load.__doc__
    yaml.safe_load = safe_load


_fast_yaml()
