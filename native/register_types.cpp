#include "voxels.h"
#include "routes.h"
#include "nostr_crypto.h"
#include <godot_cpp/godot.hpp>

using namespace godot;

static void register_kirschtal(ModuleInitializationLevel level) {
    if (level != MODULE_INITIALIZATION_LEVEL_SCENE) return;
    GDREGISTER_CLASS(Voxels);
    GDREGISTER_CLASS(Routes);
    GDREGISTER_CLASS(NostrCrypto);
}

extern "C" GDExtensionBool GDE_EXPORT kirschtal_init(
        GDExtensionInterfaceGetProcAddress get_proc, GDExtensionClassLibraryPtr library,
        GDExtensionInitialization *initialization) {
    GDExtensionBinding::InitObject init(get_proc, library, initialization);
    init.register_initializer(register_kirschtal);
    init.set_minimum_library_initialization_level(MODULE_INITIALIZATION_LEVEL_SCENE);
    return init.init();
}
