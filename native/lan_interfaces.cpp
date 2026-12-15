#include "lan_interfaces.h"
#include <godot_cpp/core/class_db.hpp>
#ifdef _WIN32
#include <winsock2.h>
#include <ws2tcpip.h>
#include <iphlpapi.h>
#include <vector>
#else
#include <arpa/inet.h>
#include <ifaddrs.h>
#include <net/if.h>
#endif

using namespace godot;

void LanInterfaces::_bind_methods() {
    ClassDB::bind_static_method("LanInterfaces", D_METHOD("broadcasts"), &LanInterfaces::broadcasts);
}

// Godot lists adapter addresses without their subnet masks. A limited broadcast
// to 255.255.255.255 can miss links that don't have the default route.
static void add_subnet(Dictionary &result, uint32_t address, uint32_t mask) {
    if (!mask || ntohl(mask) >= 0xfffffffeu) return; // /31 and /32 have no broadcast
    const uint32_t broadcast = address | ~mask;
    char source[INET_ADDRSTRLEN], target[INET_ADDRSTRLEN];
    if (inet_ntop(AF_INET, &address, source, sizeof(source)) &&
            inet_ntop(AF_INET, &broadcast, target, sizeof(target))) {
        result[String(source)] = String(target);
    }
}

Dictionary LanInterfaces::broadcasts() {
    Dictionary result;
#ifdef _WIN32
    ULONG size = 0;
    if (GetIpAddrTable(nullptr, &size, FALSE) != ERROR_INSUFFICIENT_BUFFER) return result;
    std::vector<unsigned char> buffer(size);
    auto *table = reinterpret_cast<MIB_IPADDRTABLE *>(buffer.data());
    if (GetIpAddrTable(table, &size, FALSE) != NO_ERROR) return result;
    for (DWORD i = 0; i < table->dwNumEntries; ++i) {
        const auto &row = table->table[i];
        add_subnet(result, row.dwAddr, row.dwMask);
    }
#else
    ifaddrs *list = nullptr;
    if (getifaddrs(&list) != 0) return result;
    for (auto *iface = list; iface; iface = iface->ifa_next) {
        if (!(iface->ifa_flags & IFF_UP) || !(iface->ifa_flags & IFF_BROADCAST) ||
                !iface->ifa_addr || iface->ifa_addr->sa_family != AF_INET || !iface->ifa_netmask) continue;
        const auto *ip = reinterpret_cast<const sockaddr_in *>(iface->ifa_addr);
        const auto *mask = reinterpret_cast<const sockaddr_in *>(iface->ifa_netmask);
        add_subnet(result, ip->sin_addr.s_addr, mask->sin_addr.s_addr);
    }
    freeifaddrs(list);
#endif
    return result;
}
