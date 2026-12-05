/* Project-local Python host with Optimus high-performance GPU hints. */
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
__declspec(dllexport) DWORD NvOptimusEnablement=1;
__declspec(dllexport) int AmdPowerXpressRequestHighPerformance=1;
int main(int argc,char** argv){
 const wchar_t* home=L"C:\\Users\\DELL\\AppData\\Local\\Programs\\Python\\Python313";
 SetDllDirectoryW(home);SetEnvironmentVariableW(L"PYTHONHOME",home);
 HMODULE py=LoadLibraryW(L"python313.dll");if(!py){fprintf(stderr,"Python 3.13 DLL unavailable\n");return 1;}
 int (*run)(int,char**)= (int(*)(int,char**))GetProcAddress(py,"Py_BytesMain");
 char** args=calloc(argc+2,sizeof(char*));args[0]="python";args[1]="E:\\3D_fireworks\\main.py";
 int first=1;if(argc>2&&strcmp(argv[1],"--script")==0){args[1]=argv[2];first=3;}
 int count=2;for(int i=first;i<argc;i++)args[count++]=argv[i];return run(count,args);
}
