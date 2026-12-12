import QtQuick
import QtQuick3D

Node {
    id: root
    objectName: "Root"

    // Resources
    PrincipledMaterial {
        id: mat_Armor_Graphite_Light_material
        objectName: "MAT_Armor_Graphite_Light"
        baseColor: "#ff616c7c"
        metalness: 0.800000011920929
        roughness: 0.5
        cullMode: PrincipledMaterial.NoCulling
        alphaMode: PrincipledMaterial.Opaque
    }
    PrincipledMaterial {
        id: mat_Armor_Graphite_material
        objectName: "MAT_Armor_Graphite"
        baseColor: "#ff4a5462"
        metalness: 0.800000011920929
        roughness: 0.550000011920929
        cullMode: PrincipledMaterial.NoCulling
        alphaMode: PrincipledMaterial.Opaque
    }
    PrincipledMaterial {
        id: mat_Silver_Satin_material
        objectName: "MAT_Silver_Satin"
        baseColor: "#ffaeb8c4"
        metalness: 1
        roughness: 0.41999998688697815
        cullMode: PrincipledMaterial.NoCulling
        alphaMode: PrincipledMaterial.Opaque
    }
    PrincipledMaterial {
        id: mat_Black_Matte_material
        objectName: "MAT_Black_Matte"
        baseColor: "#ff212227"
        metalness: 0.8500000238418579
        roughness: 0.5
        cullMode: PrincipledMaterial.NoCulling
        alphaMode: PrincipledMaterial.Opaque
    }
    PrincipledMaterial {
        id: mat_Internal_Graphite_material
        objectName: "MAT_Internal_Graphite"
        baseColor: "#ff151b24"
        metalness: 0.8500000238418579
        roughness: 0.5
        cullMode: PrincipledMaterial.NoCulling
        alphaMode: PrincipledMaterial.Opaque
    }
    PrincipledMaterial {
        id: mat_Cavity_Dark_material
        objectName: "MAT_Cavity_Dark"
        baseColor: "#ff0d0f14"
        roughness: 0.949999988079071
        cullMode: PrincipledMaterial.NoCulling
        alphaMode: PrincipledMaterial.Opaque
    }
    PrincipledMaterial {
        id: mat_Lens_Cyan_Soft_material
        objectName: "MAT_Lens_Cyan_Soft"
        baseColor: "#ff007690"
        roughness: 0.4000000059604645
        emissiveFactor: Qt.vector3d(0.05, 0.82, 1)
        cullMode: PrincipledMaterial.NoCulling
        alphaMode: PrincipledMaterial.Opaque
    }
    PrincipledMaterial {
        id: mat_Lens_Cyan_Core_material
        objectName: "MAT_Lens_Cyan_Core"
        baseColor: "#ff007690"
        roughness: 0.4000000059604645
        emissiveFactor: Qt.vector3d(0.25, 0.9, 1)
        cullMode: PrincipledMaterial.NoCulling
        alphaMode: PrincipledMaterial.Opaque
    }
    PrincipledMaterial {
        id: mat_Lens_Glass_material
        objectName: "MAT_Lens_Glass"
        baseColor: "#4d121c27"
        roughness: 0.14000000059604645
        cullMode: PrincipledMaterial.NoCulling
        alphaMode: PrincipledMaterial.Blend
        opacity: 0.30000001192092896
    }
    PrincipledMaterial {
        id: mat_Gunmetal_material
        objectName: "MAT_Gunmetal"
        baseColor: "#ff6f737b"
        metalness: 1
        roughness: 0.5
        cullMode: PrincipledMaterial.NoCulling
        alphaMode: PrincipledMaterial.Opaque
    }
    PrincipledMaterial {
        id: mat_Iris_Steel_material
        objectName: "MAT_Iris_Steel"
        baseColor: "#ffbbc0c8"
        metalness: 1
        roughness: 0.36000001430511475
        cullMode: PrincipledMaterial.NoCulling
        alphaMode: PrincipledMaterial.Opaque
    }
    PrincipledMaterial {
        id: mat_Emissive_Cyan_material
        objectName: "MAT_Emissive_Cyan"
        baseColor: "#ff007b95"
        roughness: 0.4000000059604645
        emissiveFactor: Qt.vector3d(0, 0.704545, 1)
        cullMode: PrincipledMaterial.NoCulling
        alphaMode: PrincipledMaterial.Opaque
    }
    PrincipledMaterial {
        id: mat_Optical_Glass_material
        objectName: "MAT_Optical_Glass"
        baseColor: "#8c192738"
        roughness: 0.05000000074505806
        cullMode: PrincipledMaterial.NoCulling
        alphaMode: PrincipledMaterial.Blend
        opacity: 0.550000011920929
    }

    // Nodes:
    Node {
        id: jarvis_ROOT
        objectName: "JARVIS_ROOT"
        Node {
            id: jarvis_ROBOT
            objectName: "JARVIS_ROBOT"
            Node {
                id: pivot_FLOAT
                objectName: "PIVOT_FLOAT"
                Node {
                    id: pivot_BODY
                    objectName: "PIVOT_BODY"
                    Node {
                        id: pivot_CORE
                        objectName: "PIVOT_CORE"
                        Model {
                            id: armor_Back_Equator
                            objectName: "ARMOR_Back_Equator"
                            source: "meshes/armor_Back_Equator_mesh_mesh.mesh"
                            materials: [
                                mat_Armor_Graphite_Light_material
                            ]
                        }
                        Model {
                            id: armor_Back_Lower
                            objectName: "ARMOR_Back_Lower"
                            source: "meshes/armor_Back_Lower_mesh_mesh.mesh"
                            materials: [
                                mat_Armor_Graphite_material
                            ]
                        }
                        Model {
                            id: armor_Back_Upper
                            objectName: "ARMOR_Back_Upper"
                            source: "meshes/armor_Back_Upper_mesh_mesh.mesh"
                            materials: [
                                mat_Armor_Graphite_material
                            ]
                        }
                        Model {
                            id: armor_Bottom_Cap
                            objectName: "ARMOR_Bottom_Cap"
                            source: "meshes/armor_Bottom_Cap_mesh_mesh.mesh"
                            materials: [
                                mat_Silver_Satin_material
                            ]
                        }
                        Model {
                            id: armor_Front_Equator
                            objectName: "ARMOR_Front_Equator"
                            source: "meshes/armor_Front_Equator_mesh_mesh.mesh"
                            materials: [
                                mat_Armor_Graphite_Light_material
                            ]
                        }
                        Model {
                            id: armor_Front_Lower
                            objectName: "ARMOR_Front_Lower"
                            source: "meshes/armor_Front_Lower_mesh_mesh.mesh"
                            materials: [
                                mat_Armor_Graphite_Light_material
                            ]
                        }
                        Model {
                            id: armor_Front_Upper
                            objectName: "ARMOR_Front_Upper"
                            source: "meshes/armor_Front_Upper_mesh_mesh.mesh"
                            materials: [
                                mat_Armor_Graphite_Light_material
                            ]
                        }
                        Model {
                            id: armor_Side_Lower
                            objectName: "ARMOR_Side_Lower"
                            source: "meshes/armor_Side_Lower_mesh_mesh.mesh"
                            materials: [
                                mat_Armor_Graphite_material
                            ]
                        }
                        Model {
                            id: armor_Side_Upper
                            objectName: "ARMOR_Side_Upper"
                            source: "meshes/armor_Side_Upper_mesh_mesh.mesh"
                            materials: [
                                mat_Armor_Graphite_material
                            ]
                        }
                        Model {
                            id: armor_Top_Cap
                            objectName: "ARMOR_Top_Cap"
                            source: "meshes/armor_Top_Cap_mesh_mesh.mesh"
                            materials: [
                                mat_Silver_Satin_material
                            ]
                        }
                        Model {
                            id: core_Body
                            objectName: "CORE_Body"
                            source: "meshes/core_Body_mesh_mesh.mesh"
                            materials: [
                                mat_Black_Matte_material
                            ]
                        }
                        Model {
                            id: core_Frame_Equator
                            objectName: "CORE_Frame_Equator"
                            source: "meshes/core_Frame_Equator_mesh_mesh.mesh"
                            materials: [
                                mat_Internal_Graphite_material
                            ]
                        }
                        Model {
                            id: core_Frame_Meridian_XZ
                            objectName: "CORE_Frame_Meridian_XZ"
                            source: "meshes/core_Frame_Meridian_XZ_mesh_mesh.mesh"
                            materials: [
                                mat_Internal_Graphite_material
                            ]
                        }
                        Model {
                            id: core_Frame_Meridian_YZ
                            objectName: "CORE_Frame_Meridian_YZ"
                            source: "meshes/core_Frame_Meridian_YZ_mesh_mesh.mesh"
                            materials: [
                                mat_Internal_Graphite_material
                            ]
                        }
                        Model {
                            id: core_Rear_Hub
                            objectName: "CORE_Rear_Hub"
                            position: Qt.vector3d(0, 0, -0.052)
                            source: "meshes/core_Rear_Hub_mesh_mesh.mesh"
                            materials: [
                                mat_Internal_Graphite_material
                            ]
                        }
                        Model {
                            id: detail_Side_Socket_L
                            objectName: "DETAIL_Side_Socket_L"
                            position: Qt.vector3d(-0.054, 0, 0)
                            source: "meshes/detail_Side_Socket_L_mesh_mesh.mesh"
                            materials: [
                                mat_Cavity_Dark_material
                            ]
                        }
                        Model {
                            id: detail_Side_Socket_R
                            objectName: "DETAIL_Side_Socket_R"
                            position: Qt.vector3d(0.054, 0, 0)
                            source: "meshes/detail_Side_Socket_R_mesh_mesh.mesh"
                            materials: [
                                mat_Cavity_Dark_material
                            ]
                        }
                        Model {
                            id: detail_Vents_Back
                            objectName: "DETAIL_Vents_Back"
                            position: Qt.vector3d(0, 0.02, -0.0585)
                            source: "meshes/detail_Vents_Back_mesh_001_mesh.mesh"
                            materials: [
                                mat_Black_Matte_material
                            ]
                        }
                        Node {
                            id: pivot_LENS
                            objectName: "PIVOT_LENS"
                            position: Qt.vector3d(0, 0, 0.054)
                            Model {
                                id: detail_Housing_Screws
                                objectName: "DETAIL_Housing_Screws"
                                position: Qt.vector3d(0, 0, 0.0065)
                                source: "meshes/detail_Housing_Screws_mesh_mesh.mesh"
                                materials: [
                                    mat_Silver_Satin_material
                                ]
                            }
                            Model {
                                id: light_Lens_Ring
                                objectName: "LIGHT_Lens_Ring"
                                position: Qt.vector3d(0, 0, 0.0042)
                                source: "meshes/light_Lens_Ring_mesh_mesh.mesh"
                                materials: [
                                    mat_Lens_Cyan_Soft_material
                                ]
                            }
                            Model {
                                id: light_Lens_Ticks
                                objectName: "LIGHT_Lens_Ticks"
                                position: Qt.vector3d(0, 0, 0.008)
                                source: "meshes/light_Lens_Ticks_mesh_mesh.mesh"
                                materials: [
                                    mat_Lens_Cyan_Core_material
                                ]
                            }
                            Model {
                                id: light_Pupil_Ring
                                objectName: "LIGHT_Pupil_Ring"
                                position: Qt.vector3d(0, 0, -0.0014)
                                source: "meshes/light_Pupil_Ring_mesh_mesh.mesh"
                                materials: [
                                    mat_Lens_Cyan_Core_material
                                ]
                            }
                            Model {
                                id: opt_Chamber
                                objectName: "OPT_Chamber"
                                position: Qt.vector3d(0, 0, -0.005)
                                source: "meshes/opt_Chamber_mesh_mesh.mesh"
                                materials: [
                                    mat_Cavity_Dark_material
                                ]
                            }
                            Model {
                                id: opt_Glass
                                objectName: "OPT_Glass"
                                position: Qt.vector3d(0, 0, 0.003)
                                source: "meshes/opt_Glass_mesh_mesh.mesh"
                                materials: [
                                    mat_Lens_Glass_material
                                ]
                            }
                            Model {
                                id: opt_Housing_Barrel
                                objectName: "OPT_Housing_Barrel"
                                source: "meshes/opt_Housing_Barrel_mesh_mesh.mesh"
                                materials: [
                                    mat_Gunmetal_material
                                ]
                            }
                            Model {
                                id: opt_Housing_Flange
                                objectName: "OPT_Housing_Flange"
                                position: Qt.vector3d(0, 0, 0.007)
                                source: "meshes/opt_Housing_Flange_mesh_mesh.mesh"
                                materials: [
                                    mat_Silver_Satin_material
                                ]
                            }
                            Model {
                                id: opt_Iris_Ring
                                objectName: "OPT_Iris_Ring"
                                position: Qt.vector3d(0, 0, 0.000599999)
                                source: "meshes/opt_Iris_Ring_mesh_mesh.mesh"
                                materials: [
                                    mat_Gunmetal_material
                                ]
                            }
                            Model {
                                id: opt_Pupil
                                objectName: "OPT_Pupil"
                                position: Qt.vector3d(0, 0, -0.002)
                                source: "meshes/opt_Pupil_mesh_mesh.mesh"
                                materials: [
                                    mat_Black_Matte_material
                                ]
                            }
                            Node {
                                id: pivot_IRIS
                                objectName: "PIVOT_IRIS"
                                position: Qt.vector3d(0, 0, 0.000999998)
                                Model {
                                    id: opt_Iris_Blade_01
                                    objectName: "OPT_Iris_Blade_01"
                                    source: "meshes/opt_Iris_Blade_01_mesh_mesh.mesh"
                                    materials: [
                                        mat_Iris_Steel_material
                                    ]
                                }
                                Model {
                                    id: opt_Iris_Blade_02
                                    objectName: "OPT_Iris_Blade_02"
                                    source: "meshes/opt_Iris_Blade_02_mesh_mesh.mesh"
                                    materials: [
                                        mat_Gunmetal_material
                                    ]
                                }
                                Model {
                                    id: opt_Iris_Blade_03
                                    objectName: "OPT_Iris_Blade_03"
                                    source: "meshes/opt_Iris_Blade_03_mesh_mesh.mesh"
                                    materials: [
                                        mat_Iris_Steel_material
                                    ]
                                }
                                Model {
                                    id: opt_Iris_Blade_04
                                    objectName: "OPT_Iris_Blade_04"
                                    source: "meshes/opt_Iris_Blade_04_mesh_mesh.mesh"
                                    materials: [
                                        mat_Gunmetal_material
                                    ]
                                }
                                Model {
                                    id: opt_Iris_Blade_05
                                    objectName: "OPT_Iris_Blade_05"
                                    source: "meshes/opt_Iris_Blade_05_mesh_mesh.mesh"
                                    materials: [
                                        mat_Iris_Steel_material
                                    ]
                                }
                                Model {
                                    id: opt_Iris_Blade_06
                                    objectName: "OPT_Iris_Blade_06"
                                    source: "meshes/opt_Iris_Blade_06_mesh_mesh.mesh"
                                    materials: [
                                        mat_Gunmetal_material
                                    ]
                                }
                                Model {
                                    id: opt_Iris_Blade_07
                                    objectName: "OPT_Iris_Blade_07"
                                    source: "meshes/opt_Iris_Blade_07_mesh_mesh.mesh"
                                    materials: [
                                        mat_Iris_Steel_material
                                    ]
                                }
                                Model {
                                    id: opt_Iris_Blade_08
                                    objectName: "OPT_Iris_Blade_08"
                                    source: "meshes/opt_Iris_Blade_08_mesh_mesh.mesh"
                                    materials: [
                                        mat_Gunmetal_material
                                    ]
                                }
                            }
                        }
                        Node {
                            id: pivot_MODULE_L
                            objectName: "PIVOT_MODULE_L"
                            position: Qt.vector3d(-0.054, 0, 0)
                            Model {
                                id: light_Status_L
                                objectName: "LIGHT_Status_L"
                                position: Qt.vector3d(-0.009, 0.008, 0.009)
                                source: "meshes/light_Status_L_mesh_mesh.mesh"
                                materials: [
                                    mat_Emissive_Cyan_material
                                ]
                            }
                            Model {
                                id: side_Module_L
                                objectName: "SIDE_Module_L"
                                position: Qt.vector3d(-0.007, 0, 0)
                                source: "meshes/side_Module_L_mesh_mesh.mesh"
                                materials: [
                                    mat_Gunmetal_material
                                ]
                            }
                            Model {
                                id: side_Sensor_L
                                objectName: "SIDE_Sensor_L"
                                position: Qt.vector3d(-0.015, 0, 0)
                                source: "meshes/side_Sensor_L_mesh_mesh.mesh"
                                materials: [
                                    mat_Optical_Glass_material
                                ]
                            }
                        }
                        Node {
                            id: pivot_MODULE_R
                            objectName: "PIVOT_MODULE_R"
                            position: Qt.vector3d(0.054, 0, 0)
                            Model {
                                id: light_Status_R
                                objectName: "LIGHT_Status_R"
                                position: Qt.vector3d(0.009, 0.008, 0.009)
                                source: "meshes/light_Status_R_mesh_mesh.mesh"
                                materials: [
                                    mat_Emissive_Cyan_material
                                ]
                            }
                            Model {
                                id: side_Module_R
                                objectName: "SIDE_Module_R"
                                position: Qt.vector3d(0.007, 0, 0)
                                source: "meshes/side_Module_R_mesh_mesh.mesh"
                                materials: [
                                    mat_Gunmetal_material
                                ]
                            }
                            Model {
                                id: side_Sensor_R
                                objectName: "SIDE_Sensor_R"
                                position: Qt.vector3d(0.015, 0, 0)
                                source: "meshes/side_Sensor_R_mesh_mesh.mesh"
                                materials: [
                                    mat_Optical_Glass_material
                                ]
                            }
                        }
                        Model {
                            id: side_Mount_L
                            objectName: "SIDE_Mount_L"
                            source: "meshes/side_Mount_L_mesh.mesh"
                            materials: [
                                mat_Internal_Graphite_material
                            ]
                        }
                        Model {
                            id: side_Mount_R
                            objectName: "SIDE_Mount_R"
                            source: "meshes/side_Mount_R_mesh.mesh"
                            materials: [
                                mat_Internal_Graphite_material
                            ]
                        }
                    }
                }
                Node {
                    id: pivot_LEVITATION
                    objectName: "PIVOT_LEVITATION"
                    position: Qt.vector3d(0, -0.062, 0)
                    Model {
                        id: lev_Emitter
                        objectName: "LEV_Emitter"
                        position: Qt.vector3d(0, -0.018, 0)
                        source: "meshes/lev_Emitter_variante_mesh.mesh"
                        materials: [
                            mat_Gunmetal_material
                        ]
                    }
                    Model {
                        id: light_Energy_Core
                        objectName: "LIGHT_Energy_Core"
                        position: Qt.vector3d(0, -0.036, 0)
                        source: "meshes/light_Energy_Core_mesh_mesh.mesh"
                        materials: [
                            mat_Emissive_Cyan_material
                        ]
                    }
                    Node {
                        id: pivot_RING_LOWER
                        objectName: "PIVOT_RING_LOWER"
                        position: Qt.vector3d(0, -0.02, 0)
                        Model {
                            id: lev_Ring_Lower
                            objectName: "LEV_Ring_Lower"
                            source: "meshes/lev_Ring_Lower_mesh_mesh.mesh"
                            materials: [
                                mat_Gunmetal_material
                            ]
                        }
                        Model {
                            id: light_Lev_Ring_Lower
                            objectName: "LIGHT_Lev_Ring_Lower"
                            position: Qt.vector3d(0, 0.0014, 0)
                            source: "meshes/light_Lev_Ring_Lower_mesh_mesh.mesh"
                            materials: [
                                mat_Emissive_Cyan_material
                            ]
                        }
                    }
                    Node {
                        id: pivot_RING_UPPER
                        objectName: "PIVOT_RING_UPPER"
                        position: Qt.vector3d(0, -0.01, 0)
                        Model {
                            id: lev_Ring_Upper
                            objectName: "LEV_Ring_Upper"
                            source: "meshes/lev_Ring_Upper_mesh_mesh.mesh"
                            materials: [
                                mat_Gunmetal_material
                            ]
                        }
                        Model {
                            id: light_Lev_Ring_Upper
                            objectName: "LIGHT_Lev_Ring_Upper"
                            position: Qt.vector3d(0, 0.0014, 0)
                            source: "meshes/light_Lev_Ring_Upper_mesh_mesh.mesh"
                            materials: [
                                mat_Emissive_Cyan_material
                            ]
                        }
                    }
                }
            }
        }
    }

    // Animations:
}
