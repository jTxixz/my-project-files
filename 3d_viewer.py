import viser
import trimesh
import numpy as np

# Example 1: Create a simple 3D mesh programmatically
def create_basic_mesh():
    # Create a sphere using trimesh
    sphere = trimesh.creation.icosphere(subdivisions=3, radius=1.0)

    # Create viser server
    server = viser.ViserServer()

    # Add the sphere to the scene
    server.scene.add_mesh_simple(
        name="sphere",
        vertices=sphere.vertices,
        faces=sphere.faces,
        color=(0.6, 0.8, 1.0)
    )

    print("Sphere viewer running. Open your browser to view 3D model.")
    print("Press Ctrl+C to stop the server.")
    server.join()

# Example 2: Load a 3D model from file
def load_model_file(filepath):
    try:
        # Load using trimesh (supports OBJ, STL, PLY, GLB, etc.)
        mesh = trimesh.load(filepath)

        # Create viser server
        server = viser.ViserServer()

        # Add the mesh to the scene
        if hasattr(mesh, 'vertices') and hasattr(mesh, 'faces'):
            server.scene.add_mesh_simple(
                name="loaded_model",
                vertices=mesh.vertices,
                faces=mesh.faces,
                color=(1.0, 1.0, 1.0)
            )
            print(f"Model loaded: {filepath}")
            print("Open your browser to view the 3D model.")
            print("Press Ctrl+C to stop the server.")
            server.join()
        else:
            print("Invalid mesh format")
    except Exception as e:
        print(f"Error loading file: {e}")

# Example 3: Create a cube
def create_colored_cube():
    # Create a cube using trimesh
    cube = trimesh.creation.box(extents=[2, 2, 2])

    # Create viser server
    server = viser.ViserServer()

    # Add the cube to the scene
    server.scene.add_mesh_simple(
        name="cube",
        vertices=cube.vertices,
        faces=cube.faces,
        color=(1.0, 0.6, 0.2)
    )

    print("Cube viewer running. Open your browser to view the 3D model.")
    print("Press Ctrl+C to stop the server.")
    server.join()

if __name__ == "__main__":
    print("Choose an option:")
    print("1. Create a sphere")
    print("2. Load a 3D model file (OBJ/STL/PLY/GLB)")
    print("3. Create a cube")

    choice = input("Enter choice (1-3): ")

    if choice == "1":
        create_basic_mesh()
    elif choice == "2":
        filepath = input("Enter file path: ")
        load_model_file(filepath)
    elif choice == "3":
        create_colored_cube()
    else:
        print("Invalid choice")
