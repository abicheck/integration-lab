#include "widget.h"

impl::WidgetImpl::~WidgetImpl() = default;
int widget::count() { return 1; }
impl::WidgetImpl *widget::handle() { static impl::WidgetImpl i; return &i; }
int debug_helper() { return 42; }  // exported by accident
