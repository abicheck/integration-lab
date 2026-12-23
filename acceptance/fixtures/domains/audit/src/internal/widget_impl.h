#pragma once
// Not installed: consumers of include/widget.h cannot find this file.
namespace impl {
struct WidgetImpl {
    virtual ~WidgetImpl();
    int id = 0;
};
}
