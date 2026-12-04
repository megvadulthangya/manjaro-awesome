# Maintainer: Gyöngyösi Gábor <gabor at gshoots dot hu>

pkgname=nvidia-driver-assistant
pkgver=0.68.70.06_1.gf76a6957b8
pkgrel=1
pkgdesc="Detect and install the best NVIDIA driver packages for the system (Manjaro-only fork)"
arch=('any')
url="https://github.com/megvadulthangya/nvidia-driver-assistant"
license=('MIT' 'custom')
depends=('python' 'python-pyyaml')
makedepends=('git' 'curl' 'libarchive' 'gzip')

# The primary Production Branch family.
# Change this value when NVIDIA moves to a new Production Branch family.
_primary_branch="620"

# Empty values enable automatic version discovery within the selected branch.
# Set these only for deliberate, temporary testing against a specific release.
_primary_version_override=""
_595_version_override=""
_580_version_override=""
_470_version_override=""
_390_version_override=""
_340_version_override=""

source=(
  "git+https://github.com/megvadulthangya/nvidia-driver-assistant.git#branch=manjaro"
  "show-driver"
)

sha256sums=(
  'SKIP'
  'a0db80df56df5e4a34befb4689d97cdb2322ae09c7bb7a4e1680165da6eae3f7'
)

_nvidia_repo_base='https://developer.download.nvidia.com/compute/cuda/repos/ubuntu2404/x86_64'
_nvidia_chips_base='https://us.download.nvidia.com/XFree86/Linux-x86_64'
_nvidia_dir_base='https://download.nvidia.com/XFree86/Linux-x86_64'


_latest_deb_info() {
  local html latest_file ver

  html=$(curl -fsSL --retry 3 --retry-delay 2 --connect-timeout 10 \
    "${_nvidia_repo_base}/") || return 1

  latest_file=$(echo "$html" \
    | grep -oP 'nvidia-driver-assistant_[\d\.-]+_all\.deb' \
    | sort -V \
    | tail -n1)

  if [[ -z "$latest_file" ]]; then
    return 1
  fi

  ver=$(echo "$latest_file" \
    | sed -E 's/nvidia-driver-assistant_(.*)_all\.deb/\1/')

  echo "${ver}|${latest_file}"
}


_latest_nvidia_version() {
  local series="$1"
  local override="$2"
  local version_pattern

  if [[ "$series" =~ ^[0-9]{3}$ ]]; then
    version_pattern="${series}\.[0-9]+(\.[0-9]+)?"
  else
    case "$series" in
      580|470|390|340)
        version_pattern="${series}\.[0-9]+(\.[0-9]+)?"
        ;;
      *)
        error "Unsupported NVIDIA driver series: ${series}"
        return 1
        ;;
    esac
  fi

  # Allow deliberate version overrides for reproducible testing.
  if [[ -n "$override" ]]; then
    if [[ ! "$override" =~ ^${version_pattern}$ ]]; then
      error "Invalid NVIDIA ${series} version override: ${override}"
      return 1
    fi

    printf '%s\n' "$override"
    return 0
  fi

  local ver

  ver=$(
    set -o pipefail
    curl -fsSL --retry 3 --retry-delay 2 --connect-timeout 10 \
      "${_nvidia_dir_base}/" \
      | grep -oE "${version_pattern}" \
      | sort -Vu \
      | tail -n1
  ) || return 1

  if [[ ! "$ver" =~ ^${version_pattern}$ ]]; then
    error "Could not determine the latest NVIDIA ${series} version from the directory index"
    return 1
  fi

  printf '%s\n' "$ver"
}


_download_supportedchips() {
  local series="$1"
  local version="$2"
  local output_file="$3"
  local url="${_nvidia_chips_base}/${version}/README/supportedchips.html"

  echo "==> Downloading NVIDIA ${series} supportedchips documentation"
  echo "    Version: ${version}"
  echo "    URL: ${url}"
  echo "    Output: ${output_file}"

  rm -f "$output_file"

  curl -fL --retry 5 --retry-delay 2 --connect-timeout 10 \
    -o "$output_file" "$url" || return 1

  if [[ ! -s "$output_file" ]]; then
    error "Downloaded NVIDIA ${series} supportedchips document is empty"
    return 1
  fi
}


pkgver() {
  cd "${srcdir}/${pkgname}"

  local meta deb_ver git_hash

  meta="$(_latest_deb_info)" || return 1

  deb_ver="${meta%%|*}"
  deb_ver="${deb_ver//-/_}"
  git_hash="$(git rev-parse --short=10 HEAD)"

  printf '%s.g%s' "${deb_ver}" "${git_hash}"
}


prepare() {
  cd "${srcdir}"

  # 1. Download and unpack the upstream DEB
  #    (supported-gpus.json + EULA).
  local meta deb_file deb_url

  meta="$(_latest_deb_info)" || return 1
  deb_file="${meta#*|}"
  deb_url="${_nvidia_repo_base}/${deb_file}"

  rm -rf "debroot"
  mkdir -p "debroot"

  echo "==> Downloading upstream DEB for assets: ${deb_file}..."
  curl -fL --retry 5 -o "upstream.deb" "${deb_url}" || return 1

  echo "==> Unpacking DEB payload..."
  bsdtar -xf "upstream.deb" -C "debroot" || return 1

  local data_tar

  data_tar=$(find "debroot" -maxdepth 1 -type f \
    \( -name 'data.tar.*' -o -name 'data.tar' \) | head -n1)

  if [[ -n "$data_tar" ]]; then
    bsdtar -xf "$data_tar" -C "debroot" || return 1
    rm "$data_tar"
  fi

  # 2. Resolve the selected NVIDIA driver documentation versions.
  local nvidia_primary_version
  local nvidia_595_version
  local nvidia_580_version
  local nvidia_470_version
  local nvidia_390_version
  local nvidia_340_version
  local primary_chips_file

  primary_chips_file="supportedchips${_primary_branch}.html"

  echo "==> Determining NVIDIA driver documentation versions..."

  nvidia_primary_version="$(
    _latest_nvidia_version \
      "${_primary_branch}" \
      "${_primary_version_override}"
  )" || return 1

  nvidia_595_version="$(
    _latest_nvidia_version "595" "${_595_version_override}"
  )" || return 1

  nvidia_580_version="$(
    _latest_nvidia_version "580" "${_580_version_override}"
  )" || return 1

  nvidia_470_version="$(
    _latest_nvidia_version "470" "${_470_version_override}"
  )" || return 1

  nvidia_390_version="$(
    _latest_nvidia_version "390" "${_390_version_override}"
  )" || return 1

  nvidia_340_version="$(
    _latest_nvidia_version "340" "${_340_version_override}"
  )" || return 1

  # 3. Download the primary Production Branch document and the
  #    independently tracked 595 document.
  #    No 615 document is downloaded.
  _download_supportedchips \
    "${_primary_branch}" \
    "${nvidia_primary_version}" \
    "${primary_chips_file}" || return 1

  _download_supportedchips \
    "595" \
    "${nvidia_595_version}" \
    "supportedchips595.html" || return 1

  _download_supportedchips \
    "580" \
    "${nvidia_580_version}" \
    "supportedchips580.html" || return 1

  _download_supportedchips \
    "470" \
    "${nvidia_470_version}" \
    "supportedchips470.html" || return 1

  _download_supportedchips \
    "390" \
    "${nvidia_390_version}" \
    "supportedchips390.html" || return 1

  _download_supportedchips \
    "340" \
    "${nvidia_340_version}" \
    "supportedchips340.html" || return 1

  # 4. Copy NVIDIA documentation into the Python package data directory.
  local assistant_src="${srcdir}/${pkgname}"
  local parser_path="${assistant_src}/nvidia_driver_assistant/supported_chips.py"
  local package_data="${assistant_src}/nvidia_driver_assistant/data"

  if [[ ! -f "$parser_path" ]]; then
    error "The supportedchips parser is missing from the nvidia-driver-assistant source"
    return 1
  fi

  install -d "$package_data"

  local chips_file

  for chips_file in \
    "${primary_chips_file}" \
    supportedchips595.html \
    supportedchips580.html \
    supportedchips470.html \
    supportedchips390.html \
    supportedchips340.html
  do
    install -m644 "${srcdir}/${chips_file}" \
      "${package_data}/${chips_file}" || return 1
  done

  # 5. Validate all six documents using the parser that will be shipped.
  python3 - "$parser_path" \
    "${srcdir}/${primary_chips_file}" \
    "${srcdir}/supportedchips595.html" \
    "${srcdir}/supportedchips580.html" \
    "${srcdir}/supportedchips470.html" \
    "${srcdir}/supportedchips390.html" \
    "${srcdir}/supportedchips340.html" <<'PY' || return 1
import importlib.util
import os
import sys

(
    module_path,
    primary_path,
    legacy595_path,
    legacy580_path,
    legacy470_path,
    legacy390_path,
    legacy340_path,
) = sys.argv[1:8]

spec = importlib.util.spec_from_file_location(
    "nvidia_supported_chips",
    module_path,
)

if spec is None or spec.loader is None:
    raise SystemExit("Could not load the supportedchips parser")

module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

supported = module.validate_all_documents(
    primary_path=primary_path,
    legacy595_path=legacy595_path,
    legacy580_path=legacy580_path,
    legacy470_path=legacy470_path,
    legacy390_path=legacy390_path,
    legacy340_path=legacy340_path,
)

primary_branch = os.path.basename(primary_path)
primary_branch = primary_branch.removeprefix("supportedchips")
primary_branch = primary_branch.removesuffix(".html")

for branch in (
    primary_branch,
    "595",
    "580",
    "470",
    "390",
    "340",
):
    print(
        "Validated NVIDIA %s: %d device IDs"
        % (branch, len(supported[branch]))
    )
PY

  msg2 "All six NVIDIA supportedchips documents parsed and validated successfully"
}


package() {
  install -d "${pkgdir}/usr/bin"
  install -d "${pkgdir}/usr/share/${pkgname}"
  install -d "${pkgdir}/usr/share/doc/${pkgname}"
  install -d "${pkgdir}/usr/share/licenses/${pkgname}"

  local site_packages
  site_packages="$(python -c 'import site; print(site.getsitepackages()[0])')"

  install -d "${pkgdir}${site_packages}/nvidia_driver_assistant/data"

  msg2 "Installing main script from git source..."
  install -m755 "${srcdir}/${pkgname}/nvidia-driver-assistant" \
    "${pkgdir}/usr/bin/nvidia-driver-assistant"

  msg2 "Installing Python package (nvidia_driver_assistant/)..."
  install -m644 "${srcdir}/${pkgname}/nvidia_driver_assistant/"*.py \
    "${pkgdir}${site_packages}/nvidia_driver_assistant/"

  install -m644 "${srcdir}/${pkgname}/nvidia_driver_assistant/data/"*.yaml \
    "${pkgdir}${site_packages}/nvidia_driver_assistant/data/"

  local chips_file

  for chips_file in \
    "supportedchips${_primary_branch}.html" \
    supportedchips595.html \
    supportedchips580.html \
    supportedchips470.html \
    supportedchips390.html \
    supportedchips340.html
  do
    if [[ -f "${srcdir}/${chips_file}" ]]; then
      msg2 "Installing ${chips_file}..."

      install -m644 "${srcdir}/${chips_file}" \
        "${pkgdir}${site_packages}/nvidia_driver_assistant/data/${chips_file}"
    else
      error "${chips_file} is missing from prepare()"
      return 1
    fi
  done

  if [[ -f "${srcdir}/show-driver" ]]; then
    msg2 "Installing show-driver as nvidia-recommended-driver..."
    install -m755 "${srcdir}/show-driver" \
      "${pkgdir}/usr/bin/nvidia-recommended-driver"
  else
    error "show-driver is missing from srcdir"
    return 1
  fi

  if [[ -d "${srcdir}/debroot/usr/share/${pkgname}" ]]; then
    cp -ra "${srcdir}/debroot/usr/share/${pkgname}"/* \
      "${pkgdir}/usr/share/${pkgname}/"
  fi

  install -m644 "${srcdir}/${pkgname}/README.md" \
    "${pkgdir}/usr/share/doc/${pkgname}/README.md"

  install -m644 "${srcdir}/${pkgname}/docs/Configuration.md" \
    "${pkgdir}/usr/share/doc/${pkgname}/Configuration.md"

  install -m644 "${srcdir}/${pkgname}/COPYING" \
    "${pkgdir}/usr/share/licenses/${pkgname}/COPYING"

  local deb_doc="${srcdir}/debroot/usr/share/doc/${pkgname}"

  if [[ -f "${deb_doc}/copyright" ]]; then
    install -m644 "${deb_doc}/copyright" \
      "${pkgdir}/usr/share/licenses/${pkgname}/copyright"
  fi

  local eula="${srcdir}/debroot/usr/share/${pkgname}/driver_eula/LICENSE"

  if [[ -f "$eula" ]]; then
    install -m644 "$eula" \
      "${pkgdir}/usr/share/licenses/${pkgname}/NVIDIA-EULA"
  fi
}
