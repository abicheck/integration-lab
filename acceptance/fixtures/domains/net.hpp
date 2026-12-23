#pragma once
namespace net {
inline namespace NET_ABI {
int dial(int port);
int hang_up(int handle);
int send(int handle, int byte);
}
}
