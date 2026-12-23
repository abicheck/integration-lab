#ifdef ABI3
#define Py_LIMITED_API 0x03090000
#endif
#define PY_SSIZE_T_CLEAN
#include <Python.h>

#ifdef USE_NUMPY
#define NPY_NO_DEPRECATED_API NPY_1_7_API_VERSION
#include <numpy/arrayobject.h>
#endif
#ifdef USE_NEWER
/* Stable since 3.11, so a 3.9 floor does not have it. */
extern PyObject *PyType_GetName(PyTypeObject *);
#endif
#ifdef USE_UNSTABLE
/* Public, but never part of the stable ABI. */
extern const char *PyUnicode_AsUTF8(PyObject *);
#endif

#ifdef HELPER
struct cache { int hits; int size[HELPER]; };
int cache_size(struct cache *c) { return c->size[0]; }
#if HELPER == 1
int internal_helper(int x) { return x; }
#endif
#endif

static PyObject *transform(PyObject *self, PyObject *arg) {
    (void)self;
#ifdef USE_NEWER
    return PyType_GetName(Py_TYPE(arg));
#elif defined(USE_UNSTABLE)
    return PyLong_FromLong(PyUnicode_AsUTF8(arg)[0]);
#elif defined(USE_NUMPY)
    return PyLong_FromLong(PyArray_Check(arg));
#else
    return PyObject_Repr(arg);
#endif
}

static PyMethodDef methods[] = {{"transform", transform, METH_O, ""}, {NULL, NULL, 0, NULL}};
static struct PyModuleDef module = {PyModuleDef_HEAD_INIT, "ext", NULL, -1, methods, NULL, NULL, NULL, NULL};

PyMODINIT_FUNC PyInit_ext(void) {
#ifdef USE_NUMPY
    import_array();
#endif
    return PyModule_Create(&module);
}
