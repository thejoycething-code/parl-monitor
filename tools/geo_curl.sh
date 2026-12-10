# Sourced by job scripts: geo_curl behaves as curl, through the URL's in-country
# route when config/geo_routes.yaml lists its host and GEO_PROXY_<CC> is set
# (docs/geo-routes.md). The URL must be the last argument.
geo_curl() {
  local url="${!#}" args
  read -r -a args <<<"$(python3 -m src.geo_routes curl-args "$url" 2>/dev/null)"
  curl "${args[@]}" "$@"
}
